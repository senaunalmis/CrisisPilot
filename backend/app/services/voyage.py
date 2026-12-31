"""Where a tracked shipment is on its route, and when it arrives.

The position is an estimate from the departure time and a steady speed, not a
report from the ship.
"""
from bisect import bisect_right
from datetime import datetime, timedelta
from itertools import accumulate, pairwise
from math import ceil

from searoute.utils import distance

from app.services.route_service import (
    PASSAGES,
    find_passage_at,
    get_ports,
    passages_too_small,
)

# Distance between the points of the route that are compared with an event.
SAMPLE_STEP_NM = 25


def locate(shipment: dict, now: datetime) -> dict:
    """The estimated position: steady speed along the route since its start."""
    route = shipment["route"]
    points = route["coordinates"]
    # Distance from the start to each point.
    reached = [0, *accumulate(distance(a, b, "naut") for a, b in pairwise(points))]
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


def find_passages_ahead(shipment: dict, progress: dict) -> list[str]:
    """Ids of the passages on the rest of the route, also one that the ship is inside of."""
    if progress["remaining_nm"] <= 0:
        return []

    rest = [progress["position"], *shipment["route"]["coordinates"][progress["next_index"]:]]
    # Routes count on past 180 degrees, but the passages are within the usual range.
    points = [(x - 360 * round(x / 360), y) for x, y in rest]
    return [
        passage for passage in PASSAGES
        if any(find_passage_at(a, b, [passage]) for a, b in pairwise(points))
    ]


def find_turn(shipment: dict, progress: dict) -> dict | None:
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


def sample_rest(points: list, progress: dict) -> list[tuple[float, list[float]]]:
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


def stored_route(route: dict, started_at: datetime) -> dict:
    return {
        "started_at": started_at,
        "passages": route["passages"],
        "coordinates": [list(point) for point in route["coordinates"]],
    }


def first_route(shipment: dict) -> dict:
    """The route of the departure, also after changes on the way."""
    changes = shipment["route_changes"]
    return changes[0]["previous_route"] if changes else shipment["route"]


def departure_of(shipment: dict) -> datetime:
    return first_route(shipment)["started_at"]


def arrival_of(route: dict, speed_knots: float) -> datetime:
    points = route["coordinates"]
    distance_nm = sum(distance(a, b, "naut") for a, b in pairwise(points))
    return route["started_at"] + timedelta(hours=distance_nm / speed_knots)


def arrival_after(shipment: dict, distance_nm: float, now: datetime) -> datetime:
    # A shipment that has not left yet first waits for its departure.
    start = max(now, shipment["route"]["started_at"])
    return start + timedelta(hours=distance_nm / shipment["speed_knots"])


def is_too_large_for_panama(shipment: dict) -> bool:
    # Shipments from before this option do not have the field.
    return shipment.get("too_large_for_panama", False)


def too_small_for(shipment: dict) -> frozenset:
    return passages_too_small(is_too_large_for_panama(shipment))


def _point_at(points: list, reached: list[float], next_index: int, sailed: float) -> list[float]:
    """The point after this many miles, on the line that leads to next_index."""
    start, end = points[next_index - 1], points[next_index]
    length = reached[next_index] - reached[next_index - 1]
    share = (sailed - reached[next_index - 1]) / length if length else 1
    return [a + (b - a) * share for a, b in zip(start, end)]
