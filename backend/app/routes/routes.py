from fastapi import APIRouter, HTTPException

from app.models.route import RouteRequest
from app.routes.event_lookup import find_event_or_404
from app.services.dashboard_service import get_analysis
from app.services.route_service import (
    RouteError,
    find_passages_near,
    list_passages,
    list_ports,
    plan_routes,
)
from app.services.traffic_service import TrafficError, get_traffic

router = APIRouter()

@router.get("/routes/options")
def get_options():
    return {"ports": list_ports(), "passages": list_passages()}

@router.get("/routes/traffic")
def get_passage_traffic():
    try:
        return get_traffic()
    except TrafficError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

@router.get("/routes/affected-passages/{event_id}")
def get_affected_passages(event_id: str):
    event = find_event_or_404(event_id)
    return {"passages": find_passages_near(get_analysis(event).get("location"))}

@router.post("/routes")
def create_route_plan(request: RouteRequest):
    try:
        return plan_routes(**request.model_dump())
    except RouteError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
