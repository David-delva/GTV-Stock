from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token
from app.database import get_db
from app.models import Utilisateur
from app.schemas import LoginIn, MonMotDePasseIn, TokenOut, UtilisateurOut
from app.services import utilisateurs as svc

router = APIRouter(prefix="/auth", tags=["authentification"])


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)) -> TokenOut:
    user = svc.authentifier(db, data.email, data.password)
    return TokenOut(access_token=create_access_token(user.id, user.role), user=svc.vers_out(user))


@router.get("/me", response_model=UtilisateurOut)
def me(user: Utilisateur = Depends(get_current_user)) -> UtilisateurOut:
    return svc.vers_out(user)


@router.put("/mot-de-passe", response_model=UtilisateurOut)
def mon_mot_de_passe(
    data: MonMotDePasseIn, db: Session = Depends(get_db), user: Utilisateur = Depends(get_current_user)
) -> UtilisateurOut:
    """Chaque utilisateur connecté peut changer son propre mot de passe (ancien mot de passe exigé)."""
    return svc.changer_mon_mot_de_passe(db, user, data.ancien_mot_de_passe, data.nouveau_mot_de_passe)
