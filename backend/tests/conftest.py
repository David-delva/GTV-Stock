"""Fixtures : base SQLite temporaire par test, client HTTP, jetons par rôle."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import reset_config_caches
from app.core.security import hash_password
from app.database import SessionLocal, reset_engine
from app.models import Utilisateur
from app.services import securite


@pytest.fixture()
def client(tmp_path, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setenv("GTVSTOCK_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GTVSTOCK_BCRYPT_ROUNDS", "4")
    monkeypatch.setenv("GTVSTOCK_AUTO_SAUVEGARDE", "0")
    reset_config_caches()
    securite.tout_reinitialiser()
    reset_engine()
    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c
    reset_engine()
    reset_config_caches()


@pytest.fixture()
def db(client: TestClient) -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def _creer_compte(db: Session, email: str, role: str, mdp: str = "Secret@2026", **kw: object) -> Utilisateur:
    u = Utilisateur(
        nom_complet=kw.pop("nom_complet", f"Compte {role}"),
        email=email,
        role=role,
        password_hash=hash_password(mdp),
        peut_se_connecter=kw.pop("peut_se_connecter", True),
        actif=kw.pop("actif", True),
        service="Test",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def login(client: TestClient, email: str, mdp: str) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"email": email, "password": mdp})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def admin(client: TestClient) -> dict[str, str]:
    return login(client, "admin@gtv.ga", "Admin@2026")


@pytest.fixture()
def magasinier(client: TestClient, db: Session) -> dict[str, str]:
    _creer_compte(db, "mag@test.ga", "magasinier", nom_complet="Paul Magasin")
    return login(client, "mag@test.ga", "Secret@2026")


@pytest.fixture()
def chef(client: TestClient, db: Session) -> dict[str, str]:
    _creer_compte(db, "chef@test.ga", "chef")
    return login(client, "chef@test.ga", "Secret@2026")


@pytest.fixture()
def emprunteur(db: Session) -> Utilisateur:
    u = Utilisateur(nom_complet="Marie Emprunteuse", service="Rédaction", role="employe")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture()
def creer_compte(db: Session):
    def _f(email: str, role: str, mdp: str = "Secret@2026", **kw: object) -> Utilisateur:
        return _creer_compte(db, email, role, mdp, **kw)

    return _f


def dans(heures: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=heures)).isoformat()


def creer_materiel(client: TestClient, headers: dict[str, str], **kw: object) -> dict:
    corps = {"reference": "REF-1", "designation": "Caméra test", **kw}
    r = client.post("/api/materiels", json=corps, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()
