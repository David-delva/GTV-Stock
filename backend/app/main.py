"""Application FastAPI : API sous /api + frontend React compilé (si présent)."""
from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import APP_NAME, frontend_dist_dir, get_secret_key, get_settings, is_frozen
from app.core.errors import installer_gestionnaires
from app.database import init_db
from app.routers import (
    a_propos,
    auth,
    categories,
    dev,
    exports,
    health,
    images,
    inventaires,
    journal,
    materiels,
    mouvements,
    sauvegardes,
    stats,
    utilisateurs,
)

logger = logging.getLogger("gtvstock")


def dev_active() -> bool:
    return not is_frozen() or get_settings().dev


DELAI_PREMIERE_SAUVEGARDE = 20  # secondes : ne pas ralentir le démarrage
INTERVALLE_VERIFICATION = 3600  # secondes


async def _sauvegardes_automatiques() -> None:
    """Sauvegarde au démarrage si la dernière a plus de 24 h, puis vérification toutes les heures."""
    from app.services import sauvegardes as svc_sauvegardes

    await asyncio.sleep(DELAI_PREMIERE_SAUVEGARDE)
    while True:
        try:
            await asyncio.to_thread(svc_sauvegardes.sauvegarde_auto_si_necessaire)
        except Exception:
            logger.exception("Échec de la sauvegarde automatique.")
        await asyncio.sleep(INTERVALLE_VERIFICATION)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    get_secret_key()  # génère et persiste .secret dès le premier lancement
    tache = asyncio.create_task(_sauvegardes_automatiques()) if get_settings().auto_sauvegarde else None
    yield
    if tache is not None:
        tache.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await tache


def _monter_frontend(app: FastAPI, dist: Path) -> None:
    index = dist / "index.html"
    if not index.is_file():
        logger.info("Frontend non compilé (%s absent) : API seule.", index)
        return
    assets = dist / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")
    racine = dist.resolve()

    @app.get("/{chemin:path}", include_in_schema=False)
    def spa(chemin: str) -> FileResponse:
        if chemin == "api" or chemin.startswith("api/"):
            raise HTTPException(status_code=404, detail="Ressource introuvable.")
        if chemin:
            fichier = (racine / chemin).resolve()
            if fichier.is_relative_to(racine) and fichier.is_file():
                return FileResponse(fichier)
        return FileResponse(index, headers={"Cache-Control": "no-cache"})


def create_app() -> FastAPI:
    app = FastAPI(
        title=APP_NAME,
        lifespan=lifespan,
        docs_url="/api/docs" if dev_active() else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if dev_active() else None,
    )
    installer_gestionnaires(app)
    for module in (
        health, auth, categories, materiels, images, mouvements, utilisateurs, stats,
        journal, sauvegardes, exports, inventaires, a_propos,
    ):
        app.include_router(module.router, prefix="/api")
    if dev_active():
        app.include_router(dev.router, prefix="/api")

    @app.api_route(
        "/api/{reste:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        include_in_schema=False,
    )
    def api_inconnue(reste: str) -> None:
        raise HTTPException(status_code=404, detail="Ressource introuvable.")

    _monter_frontend(app, frontend_dist_dir())
    return app


app = create_app()
