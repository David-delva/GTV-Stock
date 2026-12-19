from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database import get_db
from app.schemas import DashboardOut, RapportOut
from app.services import stats as svc

router = APIRouter(prefix="/stats", tags=["statistiques"], dependencies=[Depends(get_current_user)])


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db)) -> DashboardOut:
    return svc.dashboard(db)


@router.get("/rapports", response_model=RapportOut)
def rapports(
    date_debut: date | None = None, date_fin: date | None = None, db: Session = Depends(get_db)
) -> RapportOut:
    return svc.rapports(db, date_debut, date_fin)
