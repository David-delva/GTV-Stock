import asyncio

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.core.errors import ErreurMetier
from app.database import get_db
from app.models import Utilisateur
from app.schemas import SauvegardeOut
from app.services import sauvegardes as svc

router = APIRouter(prefix="/sauvegardes", tags=["sauvegardes"])

_verrou = asyncio.Lock()  # une seule sauvegarde / restauration à la fois


def _detacher(db: Session, operateur: Utilisateur) -> Utilisateur:
    """Libère la connexion de la requête (la restauration remplace le fichier de base)."""
    db.expunge(operateur)
    db.close()
    return operateur


@router.get("", response_model=list[SauvegardeOut], dependencies=[Depends(require_roles("admin"))])
def lister() -> list[SauvegardeOut]:
    return svc.lister()


@router.post("", response_model=SauvegardeOut, status_code=201)
async def creer(
    db: Session = Depends(get_db), operateur: Utilisateur = Depends(require_roles("admin"))
) -> SauvegardeOut:
    op = _detacher(db, operateur)
    async with _verrou:
        return await asyncio.to_thread(svc.creer, "manuelle", op)


@router.get("/{nom}", dependencies=[Depends(require_roles("admin"))])
def telecharger(nom: str) -> FileResponse:
    return FileResponse(svc.chemin(nom), media_type="application/zip", filename=nom)


@router.delete("/{nom}", status_code=204)
def supprimer(nom: str, db: Session = Depends(get_db), operateur: Utilisateur = Depends(require_roles("admin"))) -> Response:
    svc.supprimer(nom, _detacher(db, operateur))
    return Response(status_code=204)


@router.post("/{nom}/restaurer", status_code=204)
async def restaurer(
    nom: str, db: Session = Depends(get_db), operateur: Utilisateur = Depends(require_roles("admin"))
) -> Response:
    archive = svc.chemin(nom)
    op = _detacher(db, operateur)
    async with _verrou:
        await asyncio.to_thread(svc.restaurer, archive, op, nom)
    return Response(status_code=204)


@router.post("/restaurer-fichier", status_code=204)
async def restaurer_fichier(
    request: Request, db: Session = Depends(get_db), operateur: Utilisateur = Depends(require_roles("admin"))
) -> Response:
    """Corps de la requête = contenu binaire d'une archive de sauvegarde (.zip)."""
    op = _detacher(db, operateur)
    temporaire = svc.fichier_import_temporaire()
    try:
        taille = 0
        with temporaire.open("wb") as f:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > svc.TAILLE_MAX_IMPORT:
                    raise ErreurMetier("Fichier trop volumineux.", 413)
                f.write(morceau)
        if taille == 0:
            raise ErreurMetier("Fichier vide.")
        async with _verrou:
            await asyncio.to_thread(svc.restaurer, temporaire, op, "fichier importé")
    finally:
        temporaire.unlink(missing_ok=True)
    return Response(status_code=204)
