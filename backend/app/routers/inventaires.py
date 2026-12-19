from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import GESTION, get_current_user, require_roles
from app.database import get_db
from app.models import Utilisateur
from app.schemas import InventaireDebutIn, InventaireDetail, InventaireResume, ScanInventaireIn, ScanInventaireOut
from app.services import inventaires as svc

router = APIRouter(prefix="/inventaires", tags=["inventaires"])


@router.get("", response_model=list[InventaireResume], dependencies=[Depends(get_current_user)])
def lister(db: Session = Depends(get_db)) -> list[InventaireResume]:
    return svc.lister(db)


@router.post("", response_model=InventaireResume, status_code=201)
def demarrer(
    data: InventaireDebutIn,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles(*GESTION)),
) -> InventaireResume:
    return svc.demarrer(db, operateur, data.remarque)


@router.get("/{ref}", response_model=InventaireDetail, dependencies=[Depends(get_current_user)])
def detail(ref: str, db: Session = Depends(get_db)) -> InventaireDetail:
    return svc.detail(db, ref)


@router.post("/{ref}/scan", response_model=ScanInventaireOut)
def scanner(
    ref: str,
    data: ScanInventaireIn,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles(*GESTION)),
) -> ScanInventaireOut:
    return svc.scanner(db, ref, data, operateur)


@router.delete("/{ref}/pointages/{materiel_id}", response_model=InventaireResume,
               dependencies=[Depends(require_roles(*GESTION))])
def annuler_pointage(ref: str, materiel_id: int, db: Session = Depends(get_db)) -> InventaireResume:
    return svc.annuler_pointage(db, ref, materiel_id)


@router.post("/{ref}/cloturer", response_model=InventaireDetail)
def cloturer(
    ref: str, db: Session = Depends(get_db), operateur: Utilisateur = Depends(require_roles(*GESTION))
) -> InventaireDetail:
    return svc.cloturer(db, ref, operateur)
