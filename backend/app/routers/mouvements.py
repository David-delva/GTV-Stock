from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import GESTION, get_current_user, require_roles
from app.database import get_db
from app.models import Utilisateur
from app.schemas import MouvementOut, Page, RetourIn, SortieIn
from app.services import mouvements as svc

router = APIRouter(prefix="/mouvements", tags=["mouvements"])


@router.post("/sortie", response_model=MouvementOut, status_code=201)
def sortie(
    data: SortieIn,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles(*GESTION)),
) -> MouvementOut:
    return svc.enregistrer_sortie(db, data, operateur)


@router.post("/{mouvement_id}/retour", response_model=MouvementOut)
def retour(
    mouvement_id: int,
    data: RetourIn,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles(*GESTION)),
) -> MouvementOut:
    return svc.enregistrer_retour(db, mouvement_id, data, operateur)


@router.get("", response_model=Page[MouvementOut], dependencies=[Depends(get_current_user)])
def lister(
    materiel_id: int | None = None,
    utilisateur_id: int | None = None,
    en_cours: bool | None = None,
    en_retard: bool | None = None,
    date_debut: date | None = None,
    date_fin: date | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=500),
    db: Session = Depends(get_db),
) -> Page[MouvementOut]:
    items, total, page, page_size = svc.lister(
        db,
        materiel_id=materiel_id,
        utilisateur_id=utilisateur_id,
        en_cours=en_cours,
        en_retard=en_retard,
        date_debut=date_debut,
        date_fin=date_fin,
        page=page,
        page_size=page_size,
    )
    return Page[MouvementOut](items=items, total=total, page=page, page_size=page_size)


@router.get("/en-cours", response_model=list[MouvementOut], dependencies=[Depends(get_current_user)])
def en_cours(db: Session = Depends(get_db)) -> list[MouvementOut]:
    return svc.en_cours(db)


@router.get("/retards", response_model=list[MouvementOut], dependencies=[Depends(get_current_user)])
def retards(db: Session = Depends(get_db)) -> list[MouvementOut]:
    return svc.retards(db)


@router.get("/{mouvement_id}", response_model=MouvementOut, dependencies=[Depends(get_current_user)])
def detail(mouvement_id: int, db: Session = Depends(get_db)) -> MouvementOut:
    return svc.get(db, mouvement_id)
