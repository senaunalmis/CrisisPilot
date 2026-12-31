from typing import Annotated

from fastapi import APIRouter, Query

from app.models.analysis import AnalysisRequest
from app.repositories.event_repository import EventRepository
from app.routes.ai_limit import LIMIT_AI_USE
from app.routes.event_lookup import find_event_or_404
from app.services.analysis_service import analyze_and_store
from app.services.elasticsearch_service import search_events

router = APIRouter()


@router.post("/analyze", dependencies=[LIMIT_AI_USE])
def analyze(request: AnalysisRequest):
    return analyze_and_store(request.event)["response"]


@router.get("/events")
def get_events():
    return {"events": [_with_string_id(event) for event in EventRepository.get_all()]}


@router.get("/events/search")
def search_stored_events(q: Annotated[str, Query(max_length=200)]):
    return {"results": search_events(q)}


# Declared after /events/search so that "search" is not read as an event id.
@router.get("/events/{event_id}")
def get_event(event_id: str):
    return _with_string_id(find_event_or_404(event_id))


def _with_string_id(event: dict) -> dict:
    return {**event, "_id": str(event["_id"])}
