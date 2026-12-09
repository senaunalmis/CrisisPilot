from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query

from app.models.decision import DecisionRequest
from app.repositories.decision_repository import DecisionRepository
from app.repositories.event_repository import EventRepository
from app.services.decision_service import DecisionError, record_decision

router = APIRouter()


def _find_event(event_id: str) -> dict:
    try:
        event = EventRepository.get_by_id(ObjectId(event_id))
    except InvalidId as error:
        raise HTTPException(status_code=404, detail="Event not found.") from error
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found.")
    return event


def _with_string_id(decision: dict) -> dict:
    return {**decision, "_id": str(decision["_id"])}


@router.post("/events/{event_id}/decisions", status_code=201)
def decide(event_id: str, request: DecisionRequest):
    try:
        return record_decision(_find_event(event_id), request)
    except DecisionError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/events/{event_id}/decisions")
def event_decisions(event_id: str):
    """Newest first. The first one is the current decision."""
    _find_event(event_id)
    return {"decisions": [_with_string_id(item) for item in DecisionRepository.for_event(event_id)]}


@router.get("/decisions")
def decision_log(limit: int = Query(default=100, ge=1, le=500)):
    return {"decisions": [_with_string_id(item) for item in DecisionRepository.latest(limit)]}
