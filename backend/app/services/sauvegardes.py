"""Sauvegardes et restauration : archive zip = base SQLite (copie cohérente) + photos + manifeste.

Les archives sont rangées dans <dossier de données>/sauvegardes/. Une sauvegarde automatique est faite
au démarrage puis toutes les 24 h ; seules les plus récentes sont conservées (les sauvegardes manuelles
ne sont jamais supprimées automatiquement).
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import sqlite3
import tempfile
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import __version__
from app.config import APP_NAME, get_data_dir, get_db_path, get_settings, reset_secret_key
from app.core.errors import ErreurMetier, Introuvable
from app.database import SessionLocal, get_engine, init_db, reset_engine, utcnow
from app.models import Utilisateur
from app.schemas import SauvegardeOut
from app.services.commun import fuseau_local
from app.services.journal import journaliser

logger = logging.getLogger("gtvstock")

TypeSauvegarde = Literal["auto", "manuelle", "securite"]
NOM_VALIDE = re.compile(r"^gtvstock_(\d{8}_\d{6})_(auto|manuelle|securite)(?:-(\d+))?\.zip$")
IMAGE_VALIDE = re.compile(r"^images/\d+/[0-9a-f]{32}\.(jpg|png|webp)$")
INTERVALLE_AUTO = timedelta(hours=24)
TAILLE_MAX_IMPORT = 2 * 1024 * 1024 * 1024  # 2 Go
DB_ARCHIVE = "gtv_stock.db"
MANIFESTE = "manifest.json"


def dossier_sauvegardes() -> Path:
    dossier = get_data_dir() / "sauvegardes"
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def _dossier_images() -> Path:
    return get_data_dir() / "images"


def _nouveau_nom(type_: TypeSauvegarde) -> Path:
    horodatage = datetime.now(fuseau_local()).strftime("%Y%m%d_%H%M%S")
    dossier = dossier_sauvegardes()
    chemin = dossier / f"gtvstock_{horodatage}_{type_}.zip"
    n = 2
    while chemin.exists():
        chemin = dossier / f"gtvstock_{horodatage}_{type_}-{n}.zip"
        n += 1
    return chemin


def _copier_base(destination: Path) -> dict[str, int]:
    """Copie cohérente de la base par l'API de sauvegarde SQLite (sûre pendant l'utilisation, mode WAL)."""
    source = sqlite3.connect(get_db_path())
    try:
        cible = sqlite3.connect(destination)
        try:
            source.backup(cible)
            compteurs = {}
            for table in ("materiels", "mouvements", "utilisateurs"):
                compteurs[f"nb_{table}"] = int(cible.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
        finally:
            cible.close()
    finally:
        source.close()
    return compteurs


def creer(type_: TypeSauvegarde = "manuelle", operateur: Utilisateur | None = None) -> SauvegardeOut:
    chemin = _nouveau_nom(type_)
    temporaire = chemin.with_suffix(".tmp")
    with tempfile.TemporaryDirectory(dir=dossier_sauvegardes()) as tmp:
        copie = Path(tmp) / DB_ARCHIVE
        compteurs = _copier_base(copie)
        nb_photos = 0
        with zipfile.ZipFile(temporaire, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(copie, DB_ARCHIVE)
            images = _dossier_images()
            if images.is_dir():
                for fichier in sorted(images.rglob("*")):
                    nom = fichier.relative_to(get_data_dir()).as_posix()
                    if fichier.is_file() and IMAGE_VALIDE.match(nom):
                        # Images déjà compressées : stockées telles quelles
                        archive.write(fichier, nom, compress_type=zipfile.ZIP_STORED)
                        nb_photos += 1
            manifeste = {
                "application": APP_NAME,
                "version": __version__,
                "date": utcnow().isoformat(),
                "type": type_,
                "nb_photos": nb_photos,
                **compteurs,
            }
            archive.writestr(MANIFESTE, json.dumps(manifeste, ensure_ascii=False, indent=2))
    temporaire.replace(chemin)
    logger.info("Sauvegarde %s créée : %s", type_, chemin.name)

    with SessionLocal() as db:
        journaliser(
            db,
            _rattacher(db, operateur),
            "SAUVEGARDE",
            "sauvegarde",
            chemin.name,
            {"type": type_, "taille": chemin.stat().st_size, "photos": nb_photos},
            nom=_nom(operateur),
        )
        db.commit()
    resultat = _vers_out(chemin)
    _rotation()
    return resultat


def _rattacher(db: Session, operateur: Utilisateur | None) -> Utilisateur | None:
    """Recharge l'opérateur dans la base courante (il peut ne pas exister après une restauration)."""
    if operateur is None:
        return None
    return db.scalar(select(Utilisateur).where(Utilisateur.id == operateur.id, Utilisateur.email == operateur.email))


def _nom(operateur: Utilisateur | None) -> str:
    return operateur.nom_complet if operateur is not None else "Système"


def _lire_manifeste(chemin: Path) -> dict[str, object]:
    try:
        with zipfile.ZipFile(chemin) as archive:
            charge = json.loads(archive.read(MANIFESTE).decode("utf-8"))
            return charge if isinstance(charge, dict) else {}
    except (KeyError, ValueError, zipfile.BadZipFile, OSError):
        return {}


def _vers_out(chemin: Path) -> SauvegardeOut:
    manifeste = _lire_manifeste(chemin)
    date_txt = manifeste.get("date")
    try:
        date = datetime.fromisoformat(str(date_txt)) if date_txt else None
    except ValueError:
        date = None
    if date is None:
        date = datetime.fromtimestamp(chemin.stat().st_mtime, tz=timezone.utc)
    nb = manifeste.get("nb_materiels")
    version = manifeste.get("version")
    return SauvegardeOut(
        nom=chemin.name,
        taille=chemin.stat().st_size,
        date=date,
        automatique=_ordre_type(chemin) == "auto",
        version=str(version) if version is not None else None,
        nb_materiels=int(nb) if isinstance(nb, int) else None,
    )


def _ordre(f: Path) -> tuple[str, int]:
    correspondance = NOM_VALIDE.match(f.name)
    assert correspondance is not None
    return correspondance.group(1), int(correspondance.group(3) or 1)


def _ordre_type(f: Path) -> str:
    correspondance = NOM_VALIDE.match(f.name)
    return correspondance.group(2) if correspondance else ""


def _archives() -> list[Path]:
    """Archives de la plus récente à la plus ancienne (horodatage du nom, puis numéro d'ordre)."""
    return sorted(
        (f for f in dossier_sauvegardes().iterdir() if f.is_file() and NOM_VALIDE.match(f.name)),
        key=_ordre,
        reverse=True,
    )


def lister() -> list[SauvegardeOut]:
    return [_vers_out(f) for f in _archives()]


def derniere_date() -> datetime | None:
    sauvegardes = lister()
    return sauvegardes[0].date if sauvegardes else None


def _rotation() -> None:
    conserver = max(1, get_settings().nb_sauvegardes_conservees)
    for type_ in ("auto", "securite"):
        archives = [f for f in _archives() if NOM_VALIDE.match(f.name).group(2) == type_]  # type: ignore[union-attr]
        for ancienne in archives[conserver:]:
            try:
                ancienne.unlink()
                logger.info("Rotation : sauvegarde %s supprimée.", ancienne.name)
            except OSError:
                logger.warning("Rotation : impossible de supprimer %s.", ancienne.name)


def chemin(nom: str) -> Path:
    if not NOM_VALIDE.match(nom):
        raise Introuvable("Sauvegarde introuvable.")
    fichier = dossier_sauvegardes() / nom
    if not fichier.is_file():
        raise Introuvable("Sauvegarde introuvable.")
    return fichier


def supprimer(nom: str, operateur: Utilisateur | None = None) -> None:
    fichier = chemin(nom)
    fichier.unlink()
    with SessionLocal() as db:
        journaliser(db, _rattacher(db, operateur), "SAUVEGARDE_SUPPRIMEE", "sauvegarde", nom, nom=_nom(operateur))
        db.commit()


def sauvegarde_auto_si_necessaire() -> SauvegardeOut | None:
    derniere = derniere_date()
    if derniere is not None and utcnow() - derniere < INTERVALLE_AUTO:
        return None
    return creer("auto")


# ---------- Restauration ----------
def _verifier_archive(archive_chemin: Path, extraction: Path) -> Path:
    """Contrôle l'archive et extrait la base dans `extraction`. Renvoie le chemin de la base extraite."""
    if not zipfile.is_zipfile(archive_chemin):
        raise ErreurMetier("Ce fichier n'est pas une sauvegarde GTV Stock valide (archive zip attendue).")
    with zipfile.ZipFile(archive_chemin) as archive:
        noms = set(archive.namelist())
        if MANIFESTE not in noms or DB_ARCHIVE not in noms:
            raise ErreurMetier("Ce fichier n'est pas une sauvegarde GTV Stock valide.")
        manifeste = _lire_manifeste(archive_chemin)
        if manifeste.get("application") != APP_NAME:
            raise ErreurMetier("Ce fichier n'est pas une sauvegarde GTV Stock valide.")
        base = extraction / DB_ARCHIVE
        with archive.open(DB_ARCHIVE) as src, base.open("wb") as dst:
            shutil.copyfileobj(src, dst)
    try:
        cnx = sqlite3.connect(base)
        try:
            integrite = cnx.execute("PRAGMA integrity_check").fetchone()[0]
            tables = {r[0] for r in cnx.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            cnx.close()
    except sqlite3.DatabaseError:
        raise ErreurMetier("La base contenue dans la sauvegarde est illisible.") from None
    if integrite != "ok":
        raise ErreurMetier("La base contenue dans la sauvegarde est endommagée.")
    if not {"materiels", "utilisateurs", "mouvements", "categories"} <= tables:
        raise ErreurMetier("La base contenue dans la sauvegarde est incomplète.")
    return base


def _remplacer_fichier(source: Path, cible: Path) -> None:
    """Remplacement avec quelques essais (Windows : fichier brièvement verrouillé)."""
    for essai in range(20):
        try:
            source.replace(cible)
            return
        except PermissionError:
            if essai == 19:
                raise
            time.sleep(0.25)


def restaurer(archive_chemin: Path, operateur: Utilisateur | None = None, origine: str | None = None) -> None:
    """Remplace la base et les photos par le contenu de l'archive.

    Une sauvegarde de sécurité de l'état actuel est faite avant. Toutes les sessions sont invalidées
    (nouvelle clé de signature des jetons) : chacun doit se reconnecter.
    """
    dossier_tmp = Path(tempfile.mkdtemp(dir=dossier_sauvegardes(), prefix=".restauration_"))
    try:
        base = _verifier_archive(archive_chemin, dossier_tmp)
        securite = creer("securite", operateur)

        # Photos extraites avant de toucher à la base
        nouvelles_images = dossier_tmp / "images"
        nouvelles_images.mkdir()
        with zipfile.ZipFile(archive_chemin) as archive:
            for nom in archive.namelist():
                if IMAGE_VALIDE.match(nom):
                    cible = dossier_tmp / nom
                    cible.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(nom) as src, cible.open("wb") as dst:
                        shutil.copyfileobj(src, dst)

        db_path = get_db_path()
        reset_engine()
        for suffixe in ("-wal", "-shm"):
            annexe = db_path.with_name(db_path.name + suffixe)
            if annexe.exists():
                annexe.unlink()
        _remplacer_fichier(base, db_path)

        images = _dossier_images()
        if images.exists():
            shutil.rmtree(images, ignore_errors=True)
        shutil.move(str(nouvelles_images), str(images))

        reset_secret_key()
        get_engine()
        init_db()  # migre une sauvegarde d'une version antérieure
        with SessionLocal() as db:
            journaliser(
                db,
                _rattacher(db, operateur),
                "RESTAURATION",
                "sauvegarde",
                origine or archive_chemin.name,
                {"sauvegarde_de_securite": securite.nom},
                nom=_nom(operateur),
            )
            db.commit()
        logger.warning("Base restaurée depuis %s (sécurité : %s).", origine or archive_chemin.name, securite.nom)
    finally:
        shutil.rmtree(dossier_tmp, ignore_errors=True)


def fichier_import_temporaire() -> Path:
    descripteur, nom = tempfile.mkstemp(dir=dossier_sauvegardes(), prefix=".import_", suffix=".zip")
    os.close(descripteur)
    return Path(nom)
