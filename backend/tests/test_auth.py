from tests.conftest import login


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_login_ok_et_me(client, admin):
    r = client.get("/api/auth/me", headers=admin)
    assert r.status_code == 200
    corps = r.json()
    assert corps["email"] == "admin@gtv.ga"
    assert corps["role"] == "admin"
    assert "password_hash" not in corps


def test_login_reponse_sans_hash(client):
    r = client.post("/api/auth/login", json={"email": "ADMIN@gtv.ga", "password": "Admin@2026"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert "password_hash" not in r.json()["user"]


def test_login_mauvais_mot_de_passe(client):
    r = client.post("/api/auth/login", json={"email": "admin@gtv.ga", "password": "faux"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Identifiants invalides ou compte non autorisé."


def test_login_compte_inactif(client, creer_compte):
    creer_compte("inactif@test.ga", "magasinier", actif=False)
    r = client.post("/api/auth/login", json={"email": "inactif@test.ga", "password": "Secret@2026"})
    assert r.status_code == 401


def test_login_sans_droit_de_connexion(client, creer_compte):
    creer_compte("sansacces@test.ga", "chef", peut_se_connecter=False)
    r = client.post("/api/auth/login", json={"email": "sansacces@test.ga", "password": "Secret@2026"})
    assert r.status_code == 401


def test_login_email_inconnu(client):
    r = client.post("/api/auth/login", json={"email": "personne@test.ga", "password": "x"})
    assert r.status_code == 401


def test_sans_jeton_401(client):
    r = client.get("/api/materiels")
    assert r.status_code == 401
    assert isinstance(r.json()["detail"], str)


def test_jeton_invalide_401(client):
    r = client.get("/api/materiels", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401


def test_compte_desactive_apres_login(client, creer_compte, admin):
    u = creer_compte("temp@test.ga", "magasinier")
    h = login(client, "temp@test.ga", "Secret@2026")
    assert client.put(f"/api/utilisateurs/{u.id}", json={"actif": False}, headers=admin).status_code == 200
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_secret_persiste(client, tmp_path):
    secret = tmp_path / ".secret"
    assert secret.exists() and len(secret.read_text()) > 40
    assert (tmp_path / "gtv_stock.db").exists()


def test_seed_minimal(client, admin):
    cats = client.get("/api/categories", headers=admin).json()
    assert len(cats) == 9
    assert "Caméras & optiques" in {c["nom"] for c in cats}


def test_erreur_validation_en_francais(client):
    r = client.post("/api/auth/login", json={"email": "a@b.c"})
    assert r.status_code == 422
    assert "obligatoire" in r.json()["detail"]


def test_api_inconnue_404_json(client):
    for methode in ("get", "post", "delete"):
        r = getattr(client, methode)("/api/nexiste-pas")
        assert r.status_code == 404
        assert r.json()["detail"] == "Ressource introuvable."
