"""Dépendances FastAPI : utilisateur courant et contrôle des rôles."""
from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.models import Utilisateur

_bearer = HTTPBearer(auto_error=False)

ROLES_CONNEXION = ("admin", "magasinier", "chef")


def _non_authentifie(message: str = "Session invalide ou expirée. Veuillez vous reconnecter.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Utilisateur:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _non_authentifie("Authentification requise.")
    charge = decode_access_token(credentials.credentials)
    if charge is None:
        raise _non_authentifie()
    try:
        user_id = int(charge.get("sub", ""))
    except (TypeError, ValueError):
        raise _non_authentifie() from None
    user = db.get(Utilisateur, user_id)
    if user is None or not user.actif or not user.peut_se_connecter or user.role not in ROLES_CONNEXION:
        raise _non_authentifie()
    return user


def require_roles(*roles: str) -> Callable[..., Utilisateur]:
    """Dépendance : l'utilisateur connecté doit avoir l'un des rôles donnés, sinon 403."""

    def _verifier(user: Utilisateur = Depends(get_current_user)) -> Utilisateur:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé : droits insuffisants.")
        return user

    return _verifier


GESTION = ("admin", "magasinier")
