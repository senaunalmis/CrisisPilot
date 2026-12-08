from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.elasticsearch_service import search_similar
from app.services.elasticsearch_service import index_event
from app.repositories.event_repository import EventRepository
from app.services.simulation_service import AnalysisError, simulate_response
from app.services.elasticsearch_service import search_events
from app.models.analysis import SimulationRequest
from datetime import datetime, timezone
router = APIRouter()

class EventRequest(BaseModel):
    event: str

def run_simulation(event_text: str) -> dict:
    try:
        return simulate_response(event_text)
    except AnalysisError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

@router.post("/analyze")
def analyze(request: EventRequest):

    result = run_simulation(
        request.event
    )

    now = datetime.now(timezone.utc)
    
    EventRepository.create(
        {
            "event_text": request.event,
            "response": result,
            "created_at": now
        }
    )

    index_event({
        "event_text": request.event,
        "risk_score": result["risk_score"],
        "crisis_level": result["crisis_level"],
        "created_at": now.isoformat()
    })
    return result

@router.get("/events")
def get_events():

    events = EventRepository.get_all()

    for event in events:
        event["_id"] = str(event["_id"])

    return {
        "events": events
    }

@router.post("/simulate")
def simulate(request: SimulationRequest):

    result = run_simulation(
        request.event
    )

    return result

@router.get("/search-events")
def search_events_endpoint(q: str):
    return {
        "results": search_events(q)
    }

@router.get("/events/search")
def search_events(q: str):

    results = search_similar(q)

    return {
        "results": [
            hit["_source"]
            for hit in results["hits"]["hits"]
        ]
    }

# Declared after /events/search so that "search" is not read as an event id.
@router.get("/events/{event_id}")
def get_event(event_id: str):
    try:
        event = EventRepository.get_by_id(ObjectId(event_id))
    except InvalidId as error:
        raise HTTPException(status_code=404, detail="Event not found.") from error

    if event is None:
        raise HTTPException(status_code=404, detail="Event not found.")

    event["_id"] = str(event["_id"])
    return event
