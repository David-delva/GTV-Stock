"""Outils de développement (désactivés dans l'exécutable)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database import get_db
from app.seed import seed_demo

router = APIRouter(prefix="/dev", tags=["développement"])


@router.post("/seed-demo", dependencies=[Depends(require_roles("admin"))])
def charger_demo(db: Session = Depends(get_db)) -> dict[str, str]:
    seed_demo(db)
    return {"detail": "Données de démonstration chargées."}
