"""Sauvegardes et restauration (v1.1)."""
from __future__ import annotations

import io
import json
import zipfile

from app.config import get_data_dir
from app.services import sauvegardes as svc
from tests.conftest import creer_materiel, login
from tests.test_images import PNG


def _creer(client, headers) -> dict:
    r = client.post("/api/sauvegardes", headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_sauvegarde_contenu(client, admin):
    m = creer_materiel(client, admin, reference="SAUV-1")
    client.post(f"/api/materiels/{m['id']}/images", content=PNG, headers=admin)
    s = _creer(client, admin)
    assert s["automatique"] is False
    assert s["nb_materiels"] == 1
    r = client.get(f"/api/sauvegardes/{s['nom']}", headers=admin)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
        noms = archive.namelist()
        manifeste = json.loads(archive.read("manifest.json"))
    assert "gtv_stock.db" in noms
    assert any(n.startswith(f"images/{m['id']}/") for n in noms)
    assert manifeste["application"] == "GTV Stock"
    assert manifeste["nb_photos"] == 1
    assert [x["nom"] for x in client.get("/api/sauvegardes", headers=admin).json()] == [s["nom"]]


def test_sauvegardes_reservees_admin(client, magasinier):
    assert client.get("/api/sauvegardes", headers=magasinier).status_code == 403
    assert client.post("/api/sauvegardes", headers=magasinier).status_code == 403


def test_noms_invalides(client, admin):
    for nom in ("..%2Fgtv_stock.db", "gtv_stock.db", "gtvstock_20260101_000000_auto.zip"):
        assert client.get(f"/api/sauvegardes/{nom}", headers=admin).status_code == 404
        assert client.post(f"/api/sauvegardes/{nom}/restaurer", headers=admin).status_code == 404


def test_rotation_des_sauvegardes_auto(client, admin, monkeypatch):
    monkeypatch.setenv("GTVSTOCK_NB_SAUVEGARDES_CONSERVEES", "3")
    from app.config import get_settings

    get_settings.cache_clear()
    for _ in range(5):
        svc.creer("auto")
    manuelle = _creer(client, admin)
    noms = [s["nom"] for s in client.get("/api/sauvegardes", headers=admin).json()]
    assert len([n for n in noms if "_auto" in n]) == 3
    assert manuelle["nom"] in noms


def test_sauvegarde_auto_si_necessaire(client):
    assert svc.sauvegarde_auto_si_necessaire() is not None
    assert svc.sauvegarde_auto_si_necessaire() is None  # moins de 24 h


def test_restauration_aller_retour(client, admin):
    m = creer_materiel(client, admin, reference="AVANT")
    client.post(f"/api/materiels/{m['id']}/images", content=PNG, headers=admin)
    s = _creer(client, admin)

    # Modifications après la sauvegarde
    creer_materiel(client, admin, reference="APRES")
    photo = client.get(f"/api/materiels/{m['id']}/images", headers=admin).json()[0]["nom"]
    client.delete(f"/api/materiels/{m['id']}/images/{photo}", headers=admin)

    r = client.post(f"/api/sauvegardes/{s['nom']}/restaurer", headers=admin)
    assert r.status_code == 204, r.text

    # Les anciennes sessions sont invalidées
    assert client.get("/api/materiels", headers=admin).status_code == 401
    headers = login(client, "admin@gtv.ga", "Admin@2026")
    refs = [x["reference"] for x in client.get("/api/materiels", headers=headers).json()["items"]]
    assert refs == ["AVANT"]
    assert len(client.get(f"/api/materiels/{m['id']}/images", headers=headers).json()) == 1
    # Sauvegarde de sécurité créée avant la restauration et restauration journalisée
    noms = [x["nom"] for x in client.get("/api/sauvegardes", headers=headers).json()]
    assert any("_securite" in n for n in noms)
    journal = client.get("/api/journal", params={"action": "RESTAURATION"}, headers=headers).json()
    assert journal["total"] == 1


def test_restauration_depuis_fichier(client, admin):
    creer_materiel(client, admin, reference="FICHIER")
    s = _creer(client, admin)
    contenu = client.get(f"/api/sauvegardes/{s['nom']}", headers=admin).content
    creer_materiel(client, admin, reference="PERDU")
    r = client.post("/api/sauvegardes/restaurer-fichier", content=contenu, headers=admin)
    assert r.status_code == 204, r.text
    headers = login(client, "admin@gtv.ga", "Admin@2026")
    refs = [x["reference"] for x in client.get("/api/materiels", headers=headers).json()["items"]]
    assert refs == ["FICHIER"]


def test_restauration_fichier_invalide(client, admin):
    creer_materiel(client, admin, reference="INTACT")
    r = client.post("/api/sauvegardes/restaurer-fichier", content=b"pas un zip", headers=admin)
    assert r.status_code == 400
    assert "sauvegarde GTV Stock valide" in r.json()["detail"]

    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"application": "GTV Stock"}))
        archive.writestr("gtv_stock.db", b"corrompu" * 100)
    r = client.post("/api/sauvegardes/restaurer-fichier", content=tampon.getvalue(), headers=admin)
    assert r.status_code == 400
    # Rien n'a changé
    assert client.get("/api/materiels", headers=admin).json()["items"][0]["reference"] == "INTACT"
    assert not list(get_data_dir().joinpath("sauvegardes").glob(".import_*"))


def test_supprimer_sauvegarde(client, admin):
    s = _creer(client, admin)
    assert client.delete(f"/api/sauvegardes/{s['nom']}", headers=admin).status_code == 204
    assert client.get("/api/sauvegardes", headers=admin).json() == []
