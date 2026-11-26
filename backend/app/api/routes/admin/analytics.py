from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.clock import get_today
from app.schemas.admin import AnalyticsResponse
from app.services import analytics_service


router = APIRouter(prefix="/analytics")


@router.get("", response_model=AnalyticsResponse)
def analytics(
    today=Depends(get_today),
    db: Session = Depends(get_db),
):
    return analytics_service.build_analytics(db, today)
