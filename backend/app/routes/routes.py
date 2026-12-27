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
from app.services.shipment_service import find_events_near_route
from app.services.traffic_service import TrafficError, get_traffic
from app.utils.clock import utc_now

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
def create_route_plan(request: RouteRequest, event_id: str | None = None):
    """With an event, each route also says how close it passes to it.

    A closed passage does not cover every place of an event: a port in front of
    the passage stays reachable, also when the event is on the way to it.
    """
    event = find_event_or_404(event_id) if event_id else None
    try:
        plan = plan_routes(**request.model_dump())
    except RouteError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    if event:
        now = utc_now()
        for route in [plan["usual"], *plan["alternatives"]]:
            nearby = find_events_near_route(route, request.speed_knots, [event], now)
            # None: not within the distance of an alert.
            route["eventDistanceKm"] = nearby[0]["distanceKm"] if nearby else None
    return plan
