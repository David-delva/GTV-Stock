import sqlite3
import sys

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app import __version__
from app.config import APP_NAME, get_data_dir, get_db_path, get_log_path, is_frozen
from app.core.deps import get_current_user, require_roles
from app.core.errors import Introuvable
from app.schemas import AProposOut
from app.services import images as svc_images
from app.services import sauvegardes as svc_sauvegardes

router = APIRouter(prefix="/a-propos", tags=["à propos"])


@router.get("", response_model=AProposOut, dependencies=[Depends(get_current_user)])
def a_propos() -> AProposOut:
    db_path = get_db_path()
    taille_base = sum(
        f.stat().st_size
        for f in (db_path, db_path.with_name(db_path.name + "-wal"))
        if f.exists()
    )
    images = get_data_dir() / "images"
    photos = [f for f in images.rglob("*") if f.is_file() and svc_images.NOM_VALIDE.match(f.name)] if images.is_dir() else []
    sauvegardes = svc_sauvegardes.lister()
    return AProposOut(
        application=APP_NAME,
        version=__version__,
        dossier_donnees=str(get_data_dir()),
        taille_base=taille_base,
        nb_photos=len(photos),
        taille_photos=sum(f.stat().st_size for f in photos),
        nb_sauvegardes=len(sauvegardes),
        derniere_sauvegarde=sauvegardes[0].date if sauvegardes else None,
        fichier_journal=str(get_log_path()),
        python=sys.version.split()[0],
        sqlite=sqlite3.sqlite_version,
        mode="exe" if is_frozen() else "developpement",
    )


@router.get("/journal-technique", dependencies=[Depends(require_roles("admin"))])
def journal_technique() -> FileResponse:
    chemin = get_log_path()
    if not chemin.is_file():
        raise Introuvable("Aucun journal technique pour l'instant.")
    return FileResponse(chemin, media_type="text/plain; charset=utf-8", filename="gtvstock.log")
