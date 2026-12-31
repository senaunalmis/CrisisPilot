"""What the arrival of a shipment means for its destination. Only dates are compared."""
from datetime import datetime
from functools import lru_cache

from app.services.route_service import find_passage_at, find_route
from app.services.voyage import (
    arrival_after,
    arrival_of,
    find_passages_ahead,
    find_turn,
    first_route,
    too_small_for,
)


def assess_impact(shipment: dict, arrives_at: datetime) -> dict:
    """What this arrival means for the destination. Only dates are compared.

    The arrival is sailing time only: port time and the way inland come on top.
    """
    def days_after(moment: datetime | None) -> float | None:
        return round((arrives_at - moment).total_seconds() / 86400, 1) if moment else None

    return {
        "arrivesAt": arrives_at,
        "delayDays": days_after(arrival_of(first_route(shipment), shipment["speed_knots"])),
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
    turn = find_turn(shipment, progress) if closed else None
    if turn is None or find_passage_at(turn["position"], turn["start"], closed):
        return None

    distance_nm = _distance_without(
        turn["start"], turn["end"], too_small_for(shipment) | frozenset(closed)
    )
    return {
        "closedPassages": closed,
        # None: no sea route is left.
        "impact": None if distance_nm is None else assess_impact(
            shipment, arrival_after(shipment, distance_nm + turn["to_start_nm"], now)
        ),
    }


@lru_cache(maxsize=1024)
def _distance_without(start: tuple, end: tuple, closed: frozenset) -> float | None:
    """Kept, because the list of shipments is loaded every minute."""
    route = find_route(start, end, closed)
    return route["distance_nm"] if route else None
