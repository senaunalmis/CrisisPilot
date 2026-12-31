"""Follows shipments on their planned route and warns of events ahead of them.

No AI model is involved. The position is an estimate from the departure time
and the speed, not a report from the ship. An alert means that an analyzed event
lies near the rest of the route. A person decides what to do about it.
"""
from bisect import bisect_right
from datetime import datetime, timedelta
from functools import lru_cache
from itertools import accumulate
from math import ceil

from bson import ObjectId
from searoute.utils import distance

from app.models.shipment import (
    AlertReviewRequest,
    DeliveryNeeds,
    RerouteRequest,
    ShipmentRequest,
)
from app.repositories.event_repository import EventRepository
from app.repositories.shipment_repository import ShipmentRepository
from app.services.dashboard_service import get_analysis
from app.services.route_service import (
    MAX_ALTERNATIVES,
    PASSAGES,
    RouteError,
    describe,
    find_distinct_routes,
    find_passage_at,
    find_passages_near,
    find_route,
    get_ports,
    passages_too_small,
    plan_routes,
)
from app.utils.clock import utc_now

ALERT_DISTANCE_KM = 300
# An analyzed event has no end date, so older ones stop raising alerts.
ALERT_MAX_AGE = timedelta(days=30)
# Distance between the points of the route that are compared with an event.
SAMPLE_STEP_NM = 25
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
        "route": _stored_route(route, request.departed_at),
        "route_changes": [],
        "reviews": [],
    }
    shipment["_id"] = ShipmentRepository.add(shipment).inserted_id
    return present(shipment, _recent_events(), utc_now())


def list_shipments() -> dict:
    events, now = _recent_events(), utc_now()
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
    events, now = _recent_events(), utc_now()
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
    _check_needed_by(changes.get("needed_by"), _departure_of(shipment))
    if changes:
        ShipmentRepository.set_needs(shipment["_id"], changes)
    return present({**shipment, **changes}, _recent_events(), utc_now())


def plan_reroute(shipment: dict, closed_passages: list[str]) -> dict:
    """Routes from the estimated position to the destination, shortest first."""
    if not set(closed_passages) <= PASSAGES.keys():
        raise RouteError("Unknown passage.")

    now = utc_now()
    progress = locate(shipment, now)
    turn = _find_turn(shipment, progress)
    if turn is None:
        raise ShipmentError("The shipment has arrived or is about to arrive.")

    current = {"distance_nm": progress["remaining_nm"]}
    options = []
    for route in find_distinct_routes(
        turn["start"],
        turn["end"],
        _too_small_for(shipment) | frozenset(closed_passages),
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
            "impact": assess_impact(shipment, _arrival_after(shipment, distance_nm, now)),
        })

    # The next point of a ship inside a passage can lie at its far end.
    inside = find_passage_at(turn["position"], turn["start"], closed_passages)
    return {
        "options": options,
        "routeVersion": len(shipment["route_changes"]),
        "insideClosedPassage": PASSAGES[inside] if inside else None,
    }


def assess_impact(shipment: dict, arrives_at: datetime) -> dict:
    """What this arrival means for the destination. Only dates are compared.

    The arrival is sailing time only: port time and the way inland come on top.
    """
    def days_after(moment: datetime | None) -> float | None:
        return round((arrives_at - moment).total_seconds() / 86400, 1) if moment else None

    return {
        "arrivesAt": arrives_at,
        "delayDays": days_after(_arrival_of(_first_route(shipment), shipment["speed_knots"])),
        # Below zero: the ship arrives this many days before.
        "daysAfterNeed": days_after(shipment.get("needed_by")),
        "daysAfterStock": days_after(shipment.get("stock_until")),
    }


def assess_closure(
    shipment: dict, progress: dict, alerts: list[dict], now: datetime
) -> dict | None:
    """The effect if the passages near the alerts that nobody reviewed were closed.

    It assumes the shortest route that is left. None when there is no such passage
    ahead, or when the ship is already inside one or about to arrive.
    """
    near = {
        passage for alert in alerts if not alert["review"] for passage in alert["affectedPassages"]
    }
    closed = [
        passage for passage in find_passages_ahead(shipment, progress) if passage in near
    ]
    turn = _find_turn(shipment, progress) if closed else None
    if turn is None or find_passage_at(turn["position"], turn["start"], closed):
        return None

    distance_nm = _distance_without(
        turn["start"], turn["end"], _too_small_for(shipment) | frozenset(closed)
    )
    return {
        "closedPassages": closed,
        # None: no sea route is left.
        "impact": None if distance_nm is None else assess_impact(
            shipment, _arrival_after(shipment, distance_nm + turn["to_start_nm"], now)
        ),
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
    new_route = _stored_route(route, max(now, previous["started_at"]))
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
    return present(updated, _recent_events(), now)


def close_shipment(shipment: dict):
    ShipmentRepository.close(shipment["_id"], utc_now())


def locate(shipment: dict, now: datetime) -> dict:
    """The estimated position: steady speed along the route since its start."""
    route = shipment["route"]
    points = route["coordinates"]
    # Distance from the start to each point.
    reached = [0, *accumulate(distance(a, b, "naut") for a, b in zip(points, points[1:]))]
    hours = max((now - route["started_at"]).total_seconds() / 3600, 0)
    sailed = min(hours * shipment["speed_knots"], reached[-1])

    next_index = min(bisect_right(reached, sailed), len(points) - 1)
    return {
        "position": _point_at(points, reached, next_index, sailed),
        "next_index": next_index,
        "reached": reached,
        "sailed_nm": sailed,
        "remaining_nm": reached[-1] - sailed,
    }


def find_alerts(
    shipment: dict, progress: dict, events: list[dict], now: datetime
) -> list[dict]:
    """Events near the rest of the route, the one that the ship reaches first on top."""
    if progress["remaining_nm"] <= 0:
        return []

    # A shipment that has not left yet first waits for its departure.
    wait_days = max((shipment["route"]["started_at"] - now).total_seconds() / 86400, 0)
    ahead = _sample_rest(shipment["route"]["coordinates"], progress)
    alerts = []
    for event in events:
        analysis = get_analysis(event)
        location = analysis.get("location")
        if not location:
            continue

        place = (location["longitude"], location["latitude"])
        distance_km, sailed_nm = min(
            (distance(place, point), sailed_nm) for sailed_nm, point in ahead
        )
        if distance_km > ALERT_DISTANCE_KM:
            continue

        event_id = str(event["_id"])
        alerts.append({
            "eventId": event_id,
            "title": event.get("title") or event.get("event_text", "")[:200],
            "locationName": location["name"],
            "crisisLevel": analysis.get("crisis_level"),
            "distanceKm": round(distance_km),
            "daysAhead": round(
                wait_days
                + (sailed_nm - progress["sailed_nm"]) / shipment["speed_knots"] / 24,
                1,
            ),
            "affectedPassages": [
                passage
                for passage in find_passages_near(location)
                if PASSAGES[passage] in shipment["route"]["passages"]
            ],
            "review": _current_review(shipment, event_id),
        })

    return sorted(alerts, key=lambda alert: alert["daysAhead"])


def find_passages_ahead(shipment: dict, progress: dict) -> list[str]:
    """Ids of the passages on the rest of the route, also one that the ship is inside of."""
    if progress["remaining_nm"] <= 0:
        return []

    rest = [progress["position"], *shipment["route"]["coordinates"][progress["next_index"]:]]
    # Routes count on past 180 degrees, but the passages are within the usual range.
    points = [(x - 360 * round(x / 360), y) for x, y in rest]
    return [
        passage for passage in PASSAGES
        if any(find_passage_at(a, b, [passage]) for a, b in zip(points, points[1:]))
    ]


def find_events_near_route(
    route: dict, speed_knots: float, events: list[dict], now: datetime
) -> list[dict]:
    """The alerts that a shipment leaving now on this route would have."""
    shipment = {
        "speed_knots": speed_knots,
        "route": _stored_route(route, now),
        "route_changes": [],
        "reviews": [],
    }
    return find_alerts(shipment, locate(shipment, now), events, now)


def present(shipment: dict, events: list[dict], now: datetime) -> dict:
    """The shipment as the interface shows it."""
    progress = locate(shipment, now)
    route = shipment["route"]
    alerts = find_alerts(shipment, progress, events, now)
    arrives_at = _arrival_of(route, shipment["speed_knots"])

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
        "tooLargeForPanama": _is_too_large_for_panama(shipment),
        "status": status,
        "routeVersion": len(shipment["route_changes"]),
        "position": progress["position"],
        "departedAt": _departure_of(shipment),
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


def _recent_events() -> list[dict]:
    return EventRepository.created_since(utc_now() - ALERT_MAX_AGE)


def _is_too_large_for_panama(shipment: dict) -> bool:
    # Shipments from before this option do not have the field.
    return shipment.get("too_large_for_panama", False)


def _too_small_for(shipment: dict) -> frozenset:
    return passages_too_small(_is_too_large_for_panama(shipment))


def _check_needed_by(needed_by: datetime | None, departed_at: datetime):
    """The stock may be used up before the departure, but a need before it is a typing error."""
    if needed_by and needed_by < departed_at:
        raise ShipmentError(NEEDED_BEFORE_DEPARTURE)


def _first_route(shipment: dict) -> dict:
    """The route of the departure, also after changes on the way."""
    changes = shipment["route_changes"]
    return changes[0]["previous_route"] if changes else shipment["route"]


def _departure_of(shipment: dict) -> datetime:
    return _first_route(shipment)["started_at"]


def _check_route_version(shipment: dict, seen_version: int):
    if seen_version != len(shipment["route_changes"]):
        raise ShipmentError(ROUTE_CHANGED)


def _choose(routes: list[dict], passages: list[str]) -> dict:
    """The chosen route. Routes are calculated again, so that none can be made up."""
    for route in routes:
        if set(route["passages"]) == set(passages):
            return route
    raise ShipmentError("This route is no longer available. Calculate the routes again.")


def _find_turn(shipment: dict, progress: dict) -> dict | None:
    """Where a new route can start. None when the ship has arrived or is about to.

    New routes start at the next point of the route. A straight line from the
    ship to another point of the network could cross land.
    """
    coordinates = shipment["route"]["coordinates"]
    if progress["next_index"] >= len(coordinates) - 1:
        return None

    turn = coordinates[progress["next_index"]]
    # Routes count on past 180 degrees, but a new one starts within the usual range.
    turns = round(turn[0] / 360)
    start = (turn[0] - 360 * turns, turn[1])
    position = (progress["position"][0] - 360 * turns, progress["position"][1])
    port = get_ports()[shipment["destination"]["code"]]
    return {
        "position": position,
        "start": start,
        "end": (port["x"], port["y"]),
        "to_start_nm": distance(position, start, "naut"),
    }


@lru_cache(maxsize=1024)
def _distance_without(start: tuple, end: tuple, closed: frozenset) -> float | None:
    """Kept, because the list of shipments is loaded every minute."""
    route = find_route(start, end, closed)
    return route["distance_nm"] if route else None


def _arrival_after(shipment: dict, distance_nm: float, now: datetime) -> datetime:
    # A shipment that has not left yet first waits for its departure.
    start = max(now, shipment["route"]["started_at"])
    return start + timedelta(hours=distance_nm / shipment["speed_knots"])


def _arrival_of(route: dict, speed_knots: float) -> datetime:
    points = route["coordinates"]
    distance_nm = sum(distance(a, b, "naut") for a, b in zip(points, points[1:]))
    return route["started_at"] + timedelta(hours=distance_nm / speed_knots)


def _stored_route(route: dict, started_at: datetime) -> dict:
    return {
        "started_at": started_at,
        "passages": route["passages"],
        "coordinates": [list(point) for point in route["coordinates"]],
    }


def _current_review(shipment: dict, event_id: str) -> dict | None:
    """The latest review of this alert. A review does not count for a later route."""
    changes = shipment["route_changes"]
    changed_at = changes[-1]["decided_at"] if changes else None
    for review in reversed(shipment["reviews"]):
        if review["event_id"] == event_id and (
            changed_at is None or review["decided_at"] > changed_at
        ):
            return {key: review[key] for key in ("decided_at", "decided_by", "reason")}
    return None


def _point_at(points: list, reached: list[float], next_index: int, sailed: float) -> list[float]:
    """The point after this many miles, on the line that leads to next_index."""
    start, end = points[next_index - 1], points[next_index]
    length = reached[next_index] - reached[next_index - 1]
    share = (sailed - reached[next_index - 1]) / length if length else 1
    return [a + (b - a) * share for a, b in zip(start, end)]


def _sample_rest(points: list, progress: dict) -> list[tuple[float, list[float]]]:
    """Points from the ship to the destination, each with its distance from the start.

    The points of the route can be hundreds of miles apart in open sea, so an
    event between two of them would otherwise be missed.
    """
    reached, sailed, remaining = (
        progress["reached"], progress["sailed_nm"], progress["remaining_nm"]
    )
    steps = ceil(remaining / SAMPLE_STEP_NM)
    samples = []
    for step in range(steps + 1):
        at = sailed + remaining * step / steps
        next_index = min(bisect_right(reached, at), len(points) - 1)
        samples.append((at, _point_at(points, reached, next_index, at)))
    return samples
