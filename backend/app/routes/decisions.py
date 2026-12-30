from fastapi import APIRouter, HTTPException, Query

from app.models.decision import DecisionRequest
from app.repositories.decision_repository import DecisionRepository
from app.routes.current_user import CurrentUser
from app.routes.event_lookup import find_event_or_404
from app.services.decision_service import DecisionError, record_decision

router = APIRouter()


def _with_string_id(decision: dict) -> dict:
    return {**decision, "_id": str(decision["_id"])}


@router.post("/events/{event_id}/decisions", status_code=201)
def decide(event_id: str, request: DecisionRequest, user: CurrentUser):
    try:
        return record_decision(find_event_or_404(event_id), request, user["name"])
    except DecisionError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/events/{event_id}/decisions")
def event_decisions(event_id: str):
    """Newest first. The first one is the current decision."""
    # The stored id, because the URL may write the same id in upper case.
    stored_id = str(find_event_or_404(event_id)["_id"])
    return {"decisions": [_with_string_id(item) for item in DecisionRepository.for_event(stored_id)]}


@router.get("/decisions")
def decision_log(limit: int = Query(default=100, ge=1, le=500)):
    return {"decisions": [_with_string_id(item) for item in DecisionRepository.latest(limit)]}
