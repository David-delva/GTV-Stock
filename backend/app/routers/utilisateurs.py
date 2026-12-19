from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.deps import GESTION, require_roles
from app.database import get_db
from app.models import Utilisateur
from app.schemas import MotDePasseIn, Page, UtilisateurCreate, UtilisateurOut, UtilisateurUpdate
from app.services import utilisateurs as svc

router = APIRouter(prefix="/utilisateurs", tags=["utilisateurs"])

RoleFiltre = Literal["admin", "magasinier", "chef", "employe"]


@router.get("", response_model=Page[UtilisateurOut], dependencies=[Depends(require_roles(*GESTION))])
def lister(
    role: RoleFiltre | None = None,
    peut_se_connecter: bool | None = None,
    actif: bool | None = None,
    compte: bool | None = Query(None, description="true : comptes (hors employés), false : emprunteurs"),
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=500),
    db: Session = Depends(get_db),
) -> Page[UtilisateurOut]:
    items, total, page, page_size = svc.lister(
        db, role=role, peut_se_connecter=peut_se_connecter, actif=actif, compte=compte, q=q, page=page, page_size=page_size
    )
    return Page[UtilisateurOut](items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=UtilisateurOut, status_code=201)
def creer(
    data: UtilisateurCreate,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles(*GESTION)),
) -> UtilisateurOut:
    return svc.creer(db, data, operateur)


@router.put("/{user_id}", response_model=UtilisateurOut)
def modifier(
    user_id: int,
    data: UtilisateurUpdate,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles(*GESTION)),
) -> UtilisateurOut:
    return svc.modifier(db, user_id, data, operateur)


@router.put("/{user_id}/mot-de-passe", status_code=204)
def mot_de_passe(
    user_id: int,
    data: MotDePasseIn,
    db: Session = Depends(get_db),
    operateur: Utilisateur = Depends(require_roles("admin")),
) -> Response:
    svc.changer_mot_de_passe(db, user_id, data.nouveau_mot_de_passe, operateur)
    return Response(status_code=204)
