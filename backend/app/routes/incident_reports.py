from fastapi import APIRouter

from app.routes.event_lookup import find_event_or_404
from app.services.incident_report_service import draft_incident_report

router = APIRouter()


@router.get("/events/{event_id}/incident-report")
def incident_report(event_id: str):
    """A draft for a person to complete. It is not sent anywhere."""
    return draft_incident_report(find_event_or_404(event_id))
