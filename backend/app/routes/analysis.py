from fastapi import APIRouter
from pydantic import BaseModel

from app.models.analysis import SimulationRequest
from app.repositories.event_repository import EventRepository
from app.routes.event_lookup import find_event_or_404
from app.services.analysis_service import analyze_and_store
from app.services.elasticsearch_service import search_events
from app.services.simulation_service import simulate_response

router = APIRouter()


class EventRequest(BaseModel):
    event: str


@router.post("/analyze")
def analyze(request: EventRequest):
    return analyze_and_store(request.event)["response"]


@router.get("/events")
def get_events():
    events = EventRepository.get_all()
    for event in events:
        event["_id"] = str(event["_id"])
    return {"events": events}


@router.post("/simulate")
def simulate(request: SimulationRequest):
    """An analysis that is not stored."""
    return simulate_response(request.event)


@router.get("/events/search")
def search_stored_events(q: str):
    return {"results": search_events(q)}


# Declared after /events/search so that "search" is not read as an event id.
@router.get("/events/{event_id}")
def get_event(event_id: str):
    event = find_event_or_404(event_id)
    event["_id"] = str(event["_id"])
    return event
