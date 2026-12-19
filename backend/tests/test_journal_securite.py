"""Journal d'audit et sécurité des comptes (v1.1)."""
from __future__ import annotations

from sqlalchemy import select

from app.models import Journal, Utilisateur
from app.services import securite
from tests.conftest import creer_materiel, dans, login


def _actions(db) -> list[str]:
    db.expire_all()
    return [j.action for j in db.scalars(select(Journal).order_by(Journal.id))]


def test_journal_trace_les_actions(client, admin, db, emprunteur):
    m = creer_materiel(client, admin, reference=None, designation="Caméra journal")
    client.put(f"/api/materiels/{m['id']}", json={"designation": "Caméra renommée"}, headers=admin)
    r = client.post(
        "/api/mouvements/sortie",
        json={"materiel_id": m["id"], "utilisateur_id": emprunteur.id, "motif": "Reportage", "date_retour_prevue": dans(5)},
        headers=admin,
    )
    client.post(f"/api/mouvements/{r.json()['id']}/retour", json={"etat_retour": "bon"}, headers=admin)
    actions = _actions(db)
    for attendu in ("CONNEXION", "MATERIEL_CREE", "MATERIEL_MODIFIE", "SORTIE", "RETOUR"):
        assert attendu in actions

    page = client.get("/api/journal", params={"action": "MATERIEL_MODIFIE"}, headers=admin).json()
    assert page["total"] == 1
    entree = page["items"][0]
    assert entree["utilisateur_nom"] == "Administrateur"
    assert entree["libelle"] == "Matériel modifié"
    assert "Caméra journal → Caméra renommée" in entree["details"]["designation"]


def test_journal_reserve_admin(client, magasinier, chef):
    assert client.get("/api/journal", headers=magasinier).status_code == 403
    assert client.get("/api/journal", headers=chef).status_code == 403


def test_journal_actions_liste(client, admin):
    codes = {a["code"] for a in client.get("/api/journal/actions", headers=admin).json()}
    assert {"SORTIE", "RESTAURATION", "INVENTAIRE_CLOTURE"} <= codes


def test_sortie_refusee_non_journalisee(client, admin, db, emprunteur):
    m = creer_materiel(client, admin, etat="hors_service")
    r = client.post(
        "/api/mouvements/sortie",
        json={"materiel_id": m["id"], "utilisateur_id": emprunteur.id, "motif": "X", "date_retour_prevue": dans(5)},
        headers=admin,
    )
    assert r.status_code == 400
    assert "SORTIE" not in _actions(db)


def test_blocage_apres_cinq_echecs(client, db):
    for _ in range(4):
        r = client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "mauvais"})
        assert r.status_code == 401
    r = client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "mauvais"})
    assert r.status_code == 429
    assert "Réessayez dans 5 minutes" in r.json()["detail"]
    # Même le bon mot de passe est refusé pendant le blocage
    r = client.post("/api/auth/login", json={"email": "ADMIN@gtv.ga", "password": "Admin@2026"})
    assert r.status_code == 429
    actions = _actions(db)
    assert actions.count("CONNEXION_ECHEC") == 5
    assert "COMPTE_BLOQUE" in actions


def test_blocage_expire(client):
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "mauvais"})
    assert securite.secondes_restantes("admin@gtv.ga") > 0
    import time

    assert securite.secondes_restantes("admin@gtv.ga", time.monotonic() + securite.DUREE_BLOCAGE_SECONDES + 1) == 0
    login(client, "admin@gtv.ga", "Admin@2026")


def test_succes_remet_le_compteur_a_zero(client):
    for _ in range(4):
        client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "mauvais"})
    login(client, "admin@gtv.ga", "Admin@2026")
    for _ in range(4):
        assert client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "x"}).status_code == 401


def test_admin_par_defaut_doit_changer_mdp(client):
    r = client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "Admin@2026"})
    assert r.json()["user"]["doit_changer_mdp"] is True


def test_changer_son_mot_de_passe(client, admin, db):
    r = client.put(
        "/api/auth/mot-de-passe",
        json={"ancien_mot_de_passe": "Admin@2026", "nouveau_mot_de_passe": "NouveauMdp2026"},
        headers=admin,
    )
    assert r.status_code == 200, r.text
    assert r.json()["doit_changer_mdp"] is False
    assert client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "Admin@2026"}).status_code == 401
    headers = login(client, "admin@gtv.ga", "NouveauMdp2026")
    assert client.get("/api/auth/me", headers=headers).json()["doit_changer_mdp"] is False
    assert "MDP_CHANGE" in _actions(db)


def test_changer_mot_de_passe_controles(client, admin, chef):
    def changer(headers, ancien, nouveau):
        return client.put(
            "/api/auth/mot-de-passe", json={"ancien_mot_de_passe": ancien, "nouveau_mot_de_passe": nouveau}, headers=headers
        )

    r = changer(admin, "faux", "NouveauMdp2026")
    assert r.status_code == 400 and r.json()["detail"] == "Mot de passe actuel incorrect."
    r = changer(admin, "Admin@2026", "court1")
    assert r.status_code == 422 and "8 caractères" in r.json()["detail"]
    r = changer(admin, "Admin@2026", "sanschiffre")
    assert r.status_code == 422 and "une lettre et un chiffre" in r.json()["detail"]
    r = changer(admin, "Admin@2026", "Admin@2026")
    assert r.status_code == 400 and "différent" in r.json()["detail"]
    # Ouvert à tous les rôles connectés
    assert changer(chef, "Secret@2026", "ChefNouveau2026").status_code == 200


def test_reinitialisation_admin_force_le_changement(client, admin, creer_compte, db):
    u = creer_compte("mag2@test.ga", "magasinier")
    r = client.put(f"/api/utilisateurs/{u.id}/mot-de-passe", json={"nouveau_mot_de_passe": "Provisoire2026"}, headers=admin)
    assert r.status_code == 204
    r = client.post("/api/auth/login", json={"email": "mag2@test.ga", "password": "Provisoire2026"})
    assert r.json()["user"]["doit_changer_mdp"] is True
    assert "MDP_REINITIALISE" in _actions(db)


def test_compte_cree_avec_mdp_doit_le_changer(client, admin):
    r = client.post(
        "/api/utilisateurs",
        json={"nom_complet": "Chef Nouveau", "email": "chefn@test.ga", "role": "chef", "peut_se_connecter": True,
              "password": "Provisoire2026"},
        headers=admin,
    )
    assert r.status_code == 201
    assert r.json()["doit_changer_mdp"] is True


def test_migration_signale_mdp_par_defaut(tmp_path, monkeypatch):
    """Base v1.0 (sans colonne doit_changer_mdp) dont l'admin a gardé Admin@2026."""
    import sqlite3

    from app.config import reset_config_caches
    from app.core.security import hash_password
    from app.database import SessionLocal, init_db, reset_engine

    monkeypatch.setenv("GTVSTOCK_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GTVSTOCK_BCRYPT_ROUNDS", "4")
    reset_config_caches()
    reset_engine()
    cnx = sqlite3.connect(tmp_path / "gtv_stock.db")
    cnx.executescript(
        """
        CREATE TABLE categories (id INTEGER PRIMARY KEY, nom VARCHAR(100) UNIQUE NOT NULL, description TEXT);
        CREATE TABLE utilisateurs (id INTEGER PRIMARY KEY, nom_complet VARCHAR(150) NOT NULL, service VARCHAR(100),
            email VARCHAR(150) UNIQUE, telephone VARCHAR(30), role VARCHAR(20) NOT NULL, password_hash VARCHAR(100),
            peut_se_connecter BOOLEAN NOT NULL, actif BOOLEAN NOT NULL);
        """
    )
    cnx.execute(
        "INSERT INTO utilisateurs VALUES (1, 'Administrateur', 'Magasin', 'admin@gtv.ga', NULL, 'admin', ?, 1, 1)",
        (hash_password("Admin@2026"),),
    )
    cnx.commit()
    cnx.close()
    try:
        init_db()
        with SessionLocal() as db:
            admin = db.get(Utilisateur, 1)
            assert admin is not None and admin.doit_changer_mdp is True
    finally:
        reset_engine()
        reset_config_caches()
