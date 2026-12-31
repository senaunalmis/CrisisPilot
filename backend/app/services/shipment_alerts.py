"""Finds analyzed events near the rest of a route. A person decides what to do about them."""
from datetime import datetime, timedelta

from searoute.utils import distance

from app.repositories.event_repository import EventRepository
from app.services.event_view import get_analysis, get_title
from app.services.route_service import PASSAGES, find_passages_near
from app.services.voyage import locate, sample_rest, stored_route
from app.utils.clock import utc_now

ALERT_DISTANCE_KM = 300
# An analyzed event has no end date, so older ones stop raising alerts.
ALERT_MAX_AGE = timedelta(days=30)


def get_recent_events() -> list[dict]:
    return EventRepository.created_since(utc_now() - ALERT_MAX_AGE)


def find_alerts(
    shipment: dict, progress: dict, events: list[dict], now: datetime
) -> list[dict]:
    """Events near the rest of the route, the one that the ship reaches first on top."""
    if progress["remaining_nm"] <= 0:
        return []

    # A shipment that has not left yet first waits for its departure.
    wait_days = max((shipment["route"]["started_at"] - now).total_seconds() / 86400, 0)
    ahead = sample_rest(shipment["route"]["coordinates"], progress)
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
            "title": get_title(event),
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


def find_events_near_route(
    route: dict, speed_knots: float, events: list[dict], now: datetime
) -> list[dict]:
    """The alerts that a shipment leaving now on this route would have."""
    shipment = {
        "speed_knots": speed_knots,
        "route": stored_route(route, now),
        "route_changes": [],
        "reviews": [],
    }
    return find_alerts(shipment, locate(shipment, now), events, now)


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
