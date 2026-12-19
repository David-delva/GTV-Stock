"""Hachage bcrypt (bibliothèque bcrypt directement) et jetons JWT (PyJWT, HS256)."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

import bcrypt
import jwt

from app.config import get_secret_key, get_settings
from app.database import utcnow

BCRYPT_MAX_BYTES = 72


def hash_password(mot_de_passe: str) -> str:
    sel = bcrypt.gensalt(rounds=get_settings().bcrypt_rounds)
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), sel).decode("utf-8")


def verify_password(mot_de_passe: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    donnees = mot_de_passe.encode("utf-8")
    if len(donnees) > BCRYPT_MAX_BYTES:
        return False
    try:
        return bcrypt.checkpw(donnees, password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, role: str) -> str:
    settings = get_settings()
    maintenant = utcnow()
    charge: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "iat": maintenant,
        "exp": maintenant + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(charge, get_secret_key(), algorithm=settings.jwt_algorithm)


def decode_access_token(jeton: str) -> dict[str, Any] | None:
    """Renvoie la charge utile si le jeton est valide, None sinon."""
    try:
        return jwt.decode(jeton, get_secret_key(), algorithms=[get_settings().jwt_algorithm])
    except jwt.PyJWTError:
        return None
