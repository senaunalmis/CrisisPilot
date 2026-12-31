from fastapi import APIRouter, Depends, HTTPException

from app.models.shipment import (
    AlertReviewRequest,
    DeliveryNeeds,
    RerouteOptionsRequest,
    RerouteRequest,
    ShipmentRequest,
)
from app.routes.current_user import CurrentUser
from app.services.route_service import RouteError
from app.services.shipment_service import (
    ShipmentError,
    close_shipment,
    find_open_shipment,
    list_shipments,
    plan_reroute,
    reroute,
    review_alert,
    track_shipment,
    update_needs,
)

router = APIRouter()


def open_shipment(shipment_id: str) -> dict:
    shipment = find_open_shipment(shipment_id)
    if shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found.")
    return shipment


def _answer(action, *args):
    try:
        return action(*args)
    except RouteError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ShipmentError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get("/shipments")
def get_shipments():
    return list_shipments()


@router.post("/shipments", status_code=201)
def create_shipment(request: ShipmentRequest):
    return _answer(track_shipment, request)


@router.post("/shipments/{shipment_id}/reviews", status_code=201)
def create_review(
    request: AlertReviewRequest, user: CurrentUser, shipment: dict = Depends(open_shipment)
):
    return _answer(review_alert, shipment, request, user["name"])


@router.post("/shipments/{shipment_id}/reroute-options")
def get_reroute_options(request: RerouteOptionsRequest, shipment: dict = Depends(open_shipment)):
    return _answer(plan_reroute, shipment, request.closed_passages)


@router.post("/shipments/{shipment_id}/reroute")
def change_route(
    request: RerouteRequest, user: CurrentUser, shipment: dict = Depends(open_shipment)
):
    return _answer(reroute, shipment, request, user["name"])


@router.post("/shipments/{shipment_id}/needs")
def change_needs(request: DeliveryNeeds, shipment: dict = Depends(open_shipment)):
    return _answer(update_needs, shipment, request)


@router.post("/shipments/{shipment_id}/close", status_code=204)
def close(shipment: dict = Depends(open_shipment)):
    close_shipment(shipment)
