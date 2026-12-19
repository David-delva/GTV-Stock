from datetime import date
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.errors import ErreurMetier
from app.database import get_db
from app.services import exports as svc

router = APIRouter(prefix="/exports", tags=["exports"], dependencies=[Depends(get_current_user)])

EtatFiltre = Literal["disponible", "en_pret", "en_reparation", "hors_service"]


def _xlsx(contenu: bytes, nom: str) -> Response:
    return Response(
        content=contenu,
        media_type=svc.MIME_XLSX,
        headers={
            "Content-Disposition": f"attachment; filename=\"{nom}\"; filename*=UTF-8''{quote(nom)}",
            "Cache-Control": "no-store",
        },
    )


@router.get("/materiels.xlsx")
def materiels(
    q: str | None = None,
    categorie_id: int | None = None,
    etat: EtatFiltre | None = None,
    db: Session = Depends(get_db),
) -> Response:
    return _xlsx(svc.xlsx_materiels(db, q=q, categorie_id=categorie_id, etat=etat), f"materiel_{svc.horodatage()}.xlsx")


@router.get("/mouvements.xlsx")
def mouvements(
    materiel_id: int | None = None,
    utilisateur_id: int | None = None,
    en_cours: bool | None = None,
    en_retard: bool | None = None,
    date_debut: date | None = None,
    date_fin: date | None = None,
    db: Session = Depends(get_db),
) -> Response:
    if date_debut and date_fin and date_debut > date_fin:
        raise ErreurMetier("La date de début doit précéder la date de fin.")
    contenu = svc.xlsx_mouvements(
        db,
        materiel_id=materiel_id,
        utilisateur_id=utilisateur_id,
        en_cours=en_cours,
        en_retard=en_retard,
        date_debut=date_debut,
        date_fin=date_fin,
    )
    return _xlsx(contenu, f"mouvements_{svc.horodatage()}.xlsx")


@router.get("/rapport.xlsx")
def rapport(date_debut: date | None = None, date_fin: date | None = None, db: Session = Depends(get_db)) -> Response:
    return _xlsx(svc.xlsx_rapport(db, date_debut, date_fin), f"rapport_{svc.horodatage()}.xlsx")


@router.get("/inventaires/{ref}.xlsx")
def inventaire(ref: str, db: Session = Depends(get_db)) -> Response:
    return _xlsx(svc.xlsx_inventaire(db, ref), f"inventaire_{ref}.xlsx")
