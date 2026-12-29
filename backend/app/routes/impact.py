from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.services.impact_service import assess_network
from app.services.route_service import RouteError

router = APIRouter()


@router.get("/impact")
def get_network_impact(closed: Annotated[list[str], Query(max_length=20)]):
    try:
        return assess_network(closed)
    except RouteError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
