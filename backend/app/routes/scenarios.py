from fastapi import APIRouter, HTTPException

from app.models.scenario import ScenarioRequest
from app.routes.current_user import CurrentUser
from app.routes.event_lookup import find_event_or_404
from app.services.route_service import RouteError
from app.services.scenario_service import list_scenarios, open_scenario, save_scenario

router = APIRouter()


@router.post("/scenarios", status_code=201)
def create_scenario(request: ScenarioRequest, user: CurrentUser):
    event = find_event_or_404(request.event_id) if request.event_id else None
    try:
        return save_scenario(request, event, user["name"])
    except RouteError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/scenarios")
def get_scenarios():
    return {"scenarios": list_scenarios()}


@router.get("/scenarios/{scenario_id}")
def get_scenario(scenario_id: str):
    scenario = open_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return scenario
