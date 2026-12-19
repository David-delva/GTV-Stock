from tests.conftest import creer_materiel, dans, login


def test_magasinier_cree_emprunteur_seulement(client, magasinier):
    r = client.post("/api/utilisateurs", json={"nom_complet": "Nouvel Emprunteur", "service": "Production"},
                    headers=magasinier)
    assert r.status_code == 201 and r.json()["role"] == "employe" and not r.json()["peut_se_connecter"]
    r = client.post("/api/utilisateurs", headers=magasinier, json={
        "nom_complet": "Pirate", "email": "p@test.ga", "role": "admin", "peut_se_connecter": True,
        "password": "Motdepasse1"})
    assert r.status_code == 403


def test_admin_gere_les_comptes(client, admin):
    r = client.post("/api/utilisateurs", headers=admin, json={
        "nom_complet": "Nouveau Chef", "email": "nchef@test.ga", "role": "chef", "peut_se_connecter": True,
        "password": "Motdepasse1"})
    assert r.status_code == 201
    assert "password" not in r.json() and "password_hash" not in r.json()
    uid = r.json()["id"]
    login(client, "nchef@test.ga", "Motdepasse1")
    assert client.put(f"/api/utilisateurs/{uid}/mot-de-passe", json={"nouveau_mot_de_passe": "Autre@2026"},
                      headers=admin).status_code == 204
    login(client, "nchef@test.ga", "Autre@2026")
    # E-mail en double
    r = client.post("/api/utilisateurs", headers=admin, json={"nom_complet": "X", "email": "NCHEF@test.ga"})
    assert r.status_code == 400


def test_compte_connexion_incoherent(client, admin):
    r = client.post("/api/utilisateurs", headers=admin, json={
        "nom_complet": "X", "email": "x@test.ga", "role": "employe", "peut_se_connecter": True,
        "password": "Motdepasse1"})
    assert r.status_code == 400
    r = client.post("/api/utilisateurs", headers=admin, json={
        "nom_complet": "X", "email": "x@test.ga", "role": "chef", "peut_se_connecter": True})
    assert r.status_code == 400


def test_mot_de_passe_admin_seulement(client, magasinier, emprunteur):
    r = client.put(f"/api/utilisateurs/{emprunteur.id}/mot-de-passe",
                   json={"nouveau_mot_de_passe": "Motdepasse1"}, headers=magasinier)
    assert r.status_code == 403


def test_liste_utilisateurs_droits(client, admin, magasinier, chef, emprunteur):
    assert client.get("/api/utilisateurs", headers=chef).status_code == 403
    r = client.get("/api/utilisateurs", params={"role": "employe"}, headers=magasinier)
    assert r.status_code == 200 and r.json()["total"] == 1
    r = client.get("/api/utilisateurs", params={"peut_se_connecter": True}, headers=admin).json()
    assert r["total"] == 3
    assert client.get("/api/utilisateurs", params={"compte": True}, headers=admin).json()["total"] == 3
    assert client.get("/api/utilisateurs", params={"compte": False}, headers=admin).json()["total"] == 1
    r = client.get("/api/utilisateurs", params={"q": "MARIE"}, headers=admin).json()
    assert r["total"] == 1


def test_admin_ne_peut_pas_se_desactiver(client, admin):
    me = client.get("/api/auth/me", headers=admin).json()
    assert client.put(f"/api/utilisateurs/{me['id']}", json={"actif": False}, headers=admin).status_code == 400


def test_magasinier_ne_modifie_pas_un_compte(client, magasinier, creer_compte):
    u = creer_compte("autre@test.ga", "chef")
    assert client.put(f"/api/utilisateurs/{u.id}", json={"service": "X"}, headers=magasinier).status_code == 403


def test_dashboard_et_rapports(client, admin, chef, emprunteur):
    m1 = creer_materiel(client, admin, reference="A")
    creer_materiel(client, admin, reference="B")
    mv = client.post("/api/mouvements/sortie", headers=admin, json={
        "materiel_id": m1["id"], "utilisateur_id": emprunteur.id, "motif": "X",
        "date_retour_prevue": dans(3)}).json()
    d = client.get("/api/stats/dashboard", headers=chef).json()
    assert d["total"] == 2 and d["par_etat"]["en_pret"] == 1 and d["par_etat"]["disponible"] == 1
    assert d["sorties_jour"] == 1 and d["retours_jour"] == 0
    assert len(d["derniers_mouvements"]) == 1
    client.post(f"/api/mouvements/{mv['id']}/retour", json={"etat_retour": "bon"}, headers=admin)
    d = client.get("/api/stats/dashboard", headers=admin).json()
    assert d["retours_jour"] == 1

    r = client.get("/api/stats/rapports", headers=chef).json()
    assert r["nb_sorties"] == 1 and r["nb_retours"] == 1
    assert r["top_materiels"][0]["reference"] == "A"
    assert r["top_emprunteurs"][0]["nom_complet"] == "Marie Emprunteuse"
    assert r["duree_moyenne_heures"] is not None
    assert r["par_categorie"][0]["categorie"] == "Sans catégorie"
    r = client.get("/api/stats/rapports", params={"date_debut": "2020-01-01", "date_fin": "2020-01-31"},
                   headers=admin).json()
    assert r["nb_sorties"] == 0
    assert client.get("/api/stats/rapports", params={"date_debut": "2020-02-01", "date_fin": "2020-01-01"},
                      headers=admin).status_code == 400


def test_seed_demo(client, admin):
    r = client.post("/api/dev/seed-demo", headers=admin)
    assert r.status_code == 200
    client.post("/api/dev/seed-demo", headers=admin)  # idempotent
    assert client.get("/api/materiels", headers=admin).json()["total"] == 15
    assert len(client.get("/api/mouvements/retards", headers=admin).json()) == 1
    assert len(client.get("/api/mouvements/en-cours", headers=admin).json()) == 2
    login(client, "magasin@gtv.ga", "Magasin@2026")
    login(client, "chef@gtv.ga", "Chef@2026")
