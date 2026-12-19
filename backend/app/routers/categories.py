from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.deps import GESTION, get_current_user, require_roles
from app.database import get_db
from app.models import Utilisateur
from app.schemas import CategorieIn, CategorieOut
from app.services import categories as svc

router = APIRouter(prefix="/categories", tags=["catégories"])


@router.get("", response_model=list[CategorieOut], dependencies=[Depends(get_current_user)])
def lister(db: Session = Depends(get_db)) -> list[CategorieOut]:
    return svc.lister(db)


@router.post("", response_model=CategorieOut, status_code=201)
def creer(
    data: CategorieIn, db: Session = Depends(get_db), operateur: Utilisateur = Depends(require_roles(*GESTION))
) -> CategorieOut:
    return svc.creer(db, data, operateur)


@router.put("/{categorie_id}", response_model=CategorieOut)
def modifier(
    categorie_id: int,
    data: CategorieIn,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles(*GESTION)),
) -> CategorieOut:
    return svc.modifier(db, categorie_id, data, operateur)


@router.delete("/{categorie_id}", status_code=204)
def supprimer(
    categorie_id: int, db: Session = Depends(get_db), operateur: Utilisateur = Depends(require_roles("admin"))
) -> Response:
    svc.supprimer(db, categorie_id, operateur)
    return Response(status_code=204)
