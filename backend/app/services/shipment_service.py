"""Follows shipments on their planned route and warns of events ahead of them.

No AI model is involved. The position is an estimate from the departure time
and the speed, not a report from the ship. An alert means that an analyzed event
lies near the rest of the route. A person decides what to do about it.
"""
from datetime import datetime

from bson import ObjectId

from app.models.shipment import (
    AlertReviewRequest,
    DeliveryNeeds,
    RerouteRequest,
    ShipmentRequest,
)
from app.repositories.shipment_repository import ShipmentRepository
from app.services.delivery_impact import assess_closure, assess_impact
from app.services.route_service import (
    MAX_ALTERNATIVES,
    PASSAGES,
    RouteError,
    describe,
    find_distinct_routes,
    find_passage_at,
    get_ports,
    plan_routes,
)
from app.services.shipment_alerts import (
    ALERT_DISTANCE_KM,
    ALERT_MAX_AGE,
    find_alerts,
    get_recent_events,
)
from app.services.voyage import (
    arrival_after,
    arrival_of,
    departure_of,
    find_passages_ahead,
    find_turn,
    is_too_large_for_panama,
    locate,
    stored_route,
    too_small_for,
)
from app.utils.clock import utc_now

NEEDED_BEFORE_DEPARTURE = "The delivery cannot be needed before the departure. Check the year."
ROUTE_CHANGED = "Somebody changed the route in the meantime. Check the new route first."


class ShipmentError(ValueError):
    """The request does not fit the current state of the shipment."""


def track_shipment(request: ShipmentRequest) -> dict:
    _check_needed_by(request.needed_by, request.departed_at)
    plan = plan_routes(
        request.origin,
        request.destination,
        request.closed_passages,
        request.speed_knots,
        request.too_large_for_panama,
    )
    route = _choose([plan["usual"], *plan["alternatives"]], request.passages)
    ports = get_ports()

    shipment = {
        "name": request.name,
        "origin": {"code": request.origin, "name": ports[request.origin]["name"]},
        "destination": {
            "code": request.destination,
            "name": ports[request.destination]["name"],
        },
        "speed_knots": request.speed_knots,
        "too_large_for_panama": request.too_large_for_panama,
        "needed_by": request.needed_by,
        "stock_until": request.stock_until,
        "created_at": utc_now(),
        "closed_at": None,
        "route": stored_route(route, request.departed_at),
        "route_changes": [],
        "reviews": [],
    }
    shipment["_id"] = ShipmentRepository.add(shipment).inserted_id
    return present(shipment, get_recent_events(), utc_now())


def list_shipments() -> dict:
    events, now = get_recent_events(), utc_now()
    return {
        "shipments": [
            present(shipment, events, now) for shipment in ShipmentRepository.get_open()
        ],
        "alertDistanceKm": ALERT_DISTANCE_KM,
        "alertMaxAgeDays": ALERT_MAX_AGE.days,
    }


def review_alert(shipment: dict, request: AlertReviewRequest, decided_by: str) -> dict:
    """Records that a person saw the alert and keeps the route."""
    _check_route_version(shipment, request.route_version)
    events, now = get_recent_events(), utc_now()
    alerts = present(shipment, events, now)["alerts"]
    if request.event_id not in {alert["eventId"] for alert in alerts}:
        raise ShipmentError("This event is no longer near the rest of the route.")

    review = {**request.model_dump(), "decided_by": decided_by, "decided_at": now}
    if not ShipmentRepository.add_review(shipment, review):
        raise ShipmentError(ROUTE_CHANGED)
    return present(
        {**shipment, "reviews": [*shipment["reviews"], review]}, events, now
    )


def update_needs(shipment: dict, needs: DeliveryNeeds) -> dict:
    """Changes the dates of the destination, for example after a new stock count.

    A date that is not part of the request stays, because somebody else may have
    changed it in the meantime.
    """
    changes = needs.model_dump(exclude_unset=True)
    _check_needed_by(changes.get("needed_by"), departure_of(shipment))
    if changes:
        ShipmentRepository.set_needs(shipment["_id"], changes)
    return present({**shipment, **changes}, get_recent_events(), utc_now())


def plan_reroute(shipment: dict, closed_passages: list[str]) -> dict:
    """Routes from the estimated position to the destination, shortest first."""
    if not set(closed_passages) <= PASSAGES.keys():
        raise RouteError("Unknown passage.")

    now = utc_now()
    progress = locate(shipment, now)
    turn = find_turn(shipment, progress)
    if turn is None:
        raise ShipmentError("The shipment has arrived or is about to arrive.")

    current = {"distance_nm": progress["remaining_nm"]}
    options = []
    for route in find_distinct_routes(
        turn["start"],
        turn["end"],
        too_small_for(shipment) | frozenset(closed_passages),
        MAX_ALTERNATIVES,
    ):
        distance_nm = route["distance_nm"] + turn["to_start_nm"]
        options.append({
            **describe(
                {
                    **route,
                    "distance_nm": distance_nm,
                    "coordinates": [turn["position"], *route["coordinates"]],
                },
                current,
                shipment["speed_knots"],
            ),
            "impact": assess_impact(shipment, arrival_after(shipment, distance_nm, now)),
        })

    # The next point of a ship inside a passage can lie at its far end.
    inside = find_passage_at(turn["position"], turn["start"], closed_passages)
    return {
        "options": options,
        "routeVersion": len(shipment["route_changes"]),
        "insideClosedPassage": PASSAGES[inside] if inside else None,
    }


def reroute(shipment: dict, request: RerouteRequest, decided_by: str) -> dict:
    """Puts the shipment on the chosen route, from its estimated position on."""
    _check_route_version(shipment, request.route_version)
    route = _choose(
        plan_reroute(shipment, request.closed_passages)["options"], request.passages
    )
    now = utc_now()
    previous = shipment["route"]
    # A shipment that has not left yet keeps its departure time.
    new_route = stored_route(route, max(now, previous["started_at"]))
    change = {
        "decided_at": now,
        "decided_by": decided_by,
        "reason": request.reason,
        "closed_passages": request.closed_passages,
        "previous_route": previous,
    }
    if not ShipmentRepository.replace_route(shipment, new_route, change):
        raise ShipmentError(ROUTE_CHANGED)

    updated = {
        **shipment,
        "route": new_route,
        "route_changes": [*shipment["route_changes"], change],
    }
    return present(updated, get_recent_events(), now)


def close_shipment(shipment: dict):
    ShipmentRepository.close(shipment["_id"], utc_now())


def present(shipment: dict, events: list[dict], now: datetime) -> dict:
    """The shipment as the interface shows it."""
    progress = locate(shipment, now)
    route = shipment["route"]
    alerts = find_alerts(shipment, progress, events, now)
    arrives_at = arrival_of(route, shipment["speed_knots"])

    if now < route["started_at"]:
        status = "planned"
    elif progress["remaining_nm"] <= 0:
        status = "arrived"
    else:
        status = "underway"

    return {
        "id": str(shipment["_id"]),
        "name": shipment["name"],
        "origin": shipment["origin"],
        "destination": shipment["destination"],
        "speedKnots": shipment["speed_knots"],
        "tooLargeForPanama": is_too_large_for_panama(shipment),
        "status": status,
        "routeVersion": len(shipment["route_changes"]),
        "position": progress["position"],
        "departedAt": departure_of(shipment),
        "startedAt": route["started_at"],
        "arrivesAt": arrives_at,
        "neededBy": shipment.get("needed_by"),
        "stockUntil": shipment.get("stock_until"),
        "impact": assess_impact(shipment, arrives_at),
        "closure": assess_closure(shipment, progress, alerts, now),
        "remainingNm": round(progress["remaining_nm"]),
        "passages": route["passages"],
        "passagesAhead": find_passages_ahead(shipment, progress),
        "coordinates": route["coordinates"],
        "alerts": alerts,
        "routeChanges": [
            {key: change[key] for key in ("decided_at", "decided_by", "reason")}
            for change in reversed(shipment["route_changes"])
        ],
    }


def find_open_shipment(shipment_id: str) -> dict | None:
    if not ObjectId.is_valid(shipment_id):
        return None
    return ShipmentRepository.get_open_by_id(ObjectId(shipment_id))


def _check_needed_by(needed_by: datetime | None, departed_at: datetime):
    """The stock may be used up before the departure, but a need before it is a typing error."""
    if needed_by and needed_by < departed_at:
        raise ShipmentError(NEEDED_BEFORE_DEPARTURE)


def _check_route_version(shipment: dict, seen_version: int):
    if seen_version != len(shipment["route_changes"]):
        raise ShipmentError(ROUTE_CHANGED)


def _choose(routes: list[dict], passages: list[str]) -> dict:
    """The chosen route. Routes are calculated again, so that none can be made up."""
    for route in routes:
        if set(route["passages"]) == set(passages):
            return route
    raise ShipmentError("This route is no longer available. Calculate the routes again.")
