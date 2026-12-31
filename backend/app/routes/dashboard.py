from fastapi import APIRouter

from app.repositories.decision_repository import DecisionRepository
from app.repositories.event_repository import EventRepository
from app.services.dashboard_service import build_dashboard_metrics

router = APIRouter()

@router.get("/dashboard/metrics")
def get_dashboard_metrics():
    return build_dashboard_metrics(EventRepository.get_all(), DecisionRepository.decided_event_ids())
