"""Journal d'audit : traçabilité des actions (qui, quoi, quand).

`journaliser()` ajoute la ligne à la session courante sans valider : elle est enregistrée dans la même
transaction que l'action journalisée (pas de trace d'une action annulée, pas d'action sans trace).
"""
from __future__ import annotations

import json
from datetime import date
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ErreurMetier
from app.models import Journal, Utilisateur
from app.schemas import JournalOut
from app.services.commun import debut_jour_utc, fin_jour_utc, paginer

LIBELLES_ACTIONS: dict[str, str] = {
    "CONNEXION": "Connexion",
    "CONNEXION_ECHEC": "Échec de connexion",
    "COMPTE_BLOQUE": "Compte bloqué temporairement",
    "MDP_CHANGE": "Mot de passe changé",
    "MDP_REINITIALISE": "Mot de passe réinitialisé",
    "MATERIEL_CREE": "Matériel créé",
    "MATERIEL_MODIFIE": "Matériel modifié",
    "MATERIEL_SUPPRIME": "Matériel supprimé",
    "CODE_BARRE_GENERE": "Code-barre généré",
    "PHOTO_AJOUTEE": "Photo ajoutée",
    "PHOTO_SUPPRIMEE": "Photo supprimée",
    "CATEGORIE_CREEE": "Catégorie créée",
    "CATEGORIE_MODIFIEE": "Catégorie modifiée",
    "CATEGORIE_SUPPRIMEE": "Catégorie supprimée",
    "SORTIE": "Sortie de matériel",
    "RETOUR": "Retour de matériel",
    "UTILISATEUR_CREE": "Utilisateur créé",
    "UTILISATEUR_MODIFIE": "Utilisateur modifié",
    "SAUVEGARDE": "Sauvegarde",
    "SAUVEGARDE_SUPPRIMEE": "Sauvegarde supprimée",
    "RESTAURATION": "Restauration",
    "INVENTAIRE_DEBUT": "Inventaire démarré",
    "INVENTAIRE_CLOTURE": "Inventaire clôturé",
}


def _texte(valeur: Any) -> Any:
    """Rend une valeur sérialisable en JSON (dates, montants…)."""
    if isinstance(valeur, (str, int, float, bool)) or valeur is None:
        return valeur
    return str(valeur)


def journaliser(
    db: Session,
    operateur: Utilisateur | None,
    action: str,
    entite: str | None = None,
    entite_id: int | str | None = None,
    details: dict[str, Any] | None = None,
    *,
    nom: str | None = None,
) -> None:
    db.add(
        Journal(
            utilisateur_id=operateur.id if operateur is not None else None,
            utilisateur_nom=operateur.nom_complet if operateur is not None else nom,
            action=action,
            entite=entite,
            entite_id=str(entite_id) if entite_id is not None else None,
            details=json.dumps({k: _texte(v) for k, v in details.items()}, ensure_ascii=False) if details else None,
        )
    )


def differences(avant: dict[str, Any], apres: dict[str, Any]) -> dict[str, Any]:
    """Champs modifiés : {champ: "ancien → nouveau"}."""
    return {
        cle: f"{_texte(avant.get(cle)) if avant.get(cle) is not None else '∅'} → "
        f"{_texte(valeur) if valeur is not None else '∅'}"
        for cle, valeur in apres.items()
        if avant.get(cle) != valeur
    }


def vers_out(j: Journal) -> JournalOut:
    details: dict[str, Any] | None = None
    if j.details:
        try:
            charge = json.loads(j.details)
            details = charge if isinstance(charge, dict) else {"valeur": charge}
        except ValueError:
            details = {"texte": j.details}
    return JournalOut(
        id=j.id,
        date=j.date,
        utilisateur_id=j.utilisateur_id,
        utilisateur_nom=j.utilisateur_nom,
        action=j.action,
        libelle=LIBELLES_ACTIONS.get(j.action, j.action),
        entite=j.entite,
        entite_id=j.entite_id,
        details=details,
    )


def lister(
    db: Session,
    *,
    date_debut: date | None = None,
    date_fin: date | None = None,
    utilisateur_id: int | None = None,
    action: str | None = None,
    entite: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[JournalOut], int, int, int]:
    if date_debut and date_fin and date_debut > date_fin:
        raise ErreurMetier("La date de début doit précéder la date de fin.")
    requete = select(Journal)
    if date_debut is not None:
        requete = requete.where(Journal.date >= debut_jour_utc(date_debut))
    if date_fin is not None:
        requete = requete.where(Journal.date < fin_jour_utc(date_fin))
    if utilisateur_id is not None:
        requete = requete.where(Journal.utilisateur_id == utilisateur_id)
    if action:
        requete = requete.where(Journal.action == action)
    if entite:
        requete = requete.where(Journal.entite == entite)
    if q and q.strip():
        motif = f"%{q.strip().lower()}%"
        requete = requete.where(
            or_(
                func.lower(Journal.details).like(motif),
                func.lower(Journal.utilisateur_nom).like(motif),
                func.lower(Journal.entite_id).like(motif),
            )
        )
    requete = requete.order_by(Journal.date.desc(), Journal.id.desc())
    items, total, page, page_size = paginer(db, requete, page, page_size)
    return [vers_out(j) for j in items], total, page, page_size
