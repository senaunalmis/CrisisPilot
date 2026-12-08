from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.elasticsearch_service import search_similar
from app.repositories.event_repository import EventRepository
from app.services.analysis_service import analyze_and_store
from app.services.simulation_service import simulate_response
from app.services.elasticsearch_service import search_events
from app.models.analysis import SimulationRequest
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

    return {
        "events": events
    }

@router.post("/simulate")
def simulate(request: SimulationRequest):

    result = simulate_response(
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
