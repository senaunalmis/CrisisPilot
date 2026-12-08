from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException

from app.models.route import RouteRequest
from app.repositories.event_repository import EventRepository
from app.services.dashboard_service import get_analysis
from app.services.route_service import (
    RouteError,
    find_passages_near,
    list_passages,
    list_ports,
    plan_routes,
)

router = APIRouter()

@router.get("/routes/options")
def get_options():
    return {"ports": list_ports(), "passages": list_passages()}

@router.get("/routes/affected-passages/{event_id}")
def get_affected_passages(event_id: str):
    try:
        event = EventRepository.get_by_id(ObjectId(event_id))
    except InvalidId as error:
        raise HTTPException(status_code=404, detail="Event not found.") from error

    if event is None:
        raise HTTPException(status_code=404, detail="Event not found.")

    return {"passages": find_passages_near(get_analysis(event).get("location"))}

@router.post("/routes")
def create_route_plan(request: RouteRequest):
    try:
        return plan_routes(**request.model_dump())
    except RouteError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
