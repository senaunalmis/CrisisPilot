"""Finds sea routes with a shortest path algorithm. No AI model is involved.

The network and the ports come from the searoute package (Oak Ridge National
Laboratory shipping lanes extended by Eurostat, and UN/LOCODE ports). It is made
for planning and analysis, not for navigation.
"""
import warnings
from functools import cache
from heapq import heappop, heappush
from itertools import count
from threading import Lock

import searoute
from searoute.utils import distance

# Passages that a crisis can close.
PASSAGES = {
    "suez": "Suez Canal",
    "babalmandab": "Bab el-Mandeb",
    "ormuz": "Strait of Hormuz",
    "bosporus": "Bosporus",
    "dardanelles": "Dardanelles",
    "gibraltar": "Strait of Gibraltar",
    "malacca": "Strait of Malacca",
    "sunda": "Sunda Strait",
    "panama": "Panama Canal",
}
# Open sea around a cape cannot be closed. These names only describe a route.
CAPES = {
    "south_africa": "Cape of Good Hope",
    "chili": "Cape Horn",
}
# searoute also counts the water in front of these passages as part of them. A
# closure would then cut off ports that ships reach without the passage, such as
# Balboa at the entrance of the Panama Canal. Only the part inside of these
# limits is the passage: west, south, east, north.
PASSAGE_LIMITS = {
    "suez": (32.2, 29.6, 32.7, 31.2),
    "panama": (-80, 8.9, -79.5, 9.3),
    "bosporus": (28.99, 41.02, 29.2, 41.3),
    "dardanelles": (26, 40, 26.9, 40.5),
}
# Ice and river passages that ordinary cargo ships cannot rely on.
NEVER_USED = ["northwest", "bering", "don-volga"]

# Longer than 370.33 m or wider than 51.25 m (Panama Canal Authority, OP Notice to
# Shipping N-1-2025). The largest container ships are both. They pass through Suez.
CLOSED_TO_LARGE_SHIPS = frozenset({"panama"})

MAX_ALTERNATIVES = 3
NEAR_PASSAGE_KM = 300
# A point this close to the line of a passage lies on it.
ON_LINE_KM = 1
# The port list also has inland places such as Denver. They are left out.
MAX_PORT_ACCESS_KM = 100

# searoute keeps the closed passages in a shared network object.
_network_lock = Lock()


class RouteError(ValueError):
    """The request names a port or passage that does not exist."""


@cache
def get_network():
    """The sea network, in which only the passages themselves can be closed."""
    network = searoute.setup_M()

    def is_inside(point, limits) -> bool:
        west, south, east, north = limits
        return west <= point[0] <= east and south <= point[1] <= north

    for start, end, edge in list(network.edges(data=True)):
        limits = PASSAGE_LIMITS.get(edge.get("passage"))
        if limits and not (is_inside(start, limits) and is_inside(end, limits)):
            # searoute keeps the two directions of a line apart.
            for direction in (network[start][end], network[end][start]):
                if "passage" in direction:
                    direction["approach"] = direction.pop("passage")

    return network


@cache
def get_ports() -> dict[str, dict]:
    network = get_network()

    def is_near_network(point) -> bool:
        return distance(point, network.kdtree.query(point)) <= MAX_PORT_ACCESS_KM

    return {
        port["port"]: port
        for _, port in searoute.setup_P().nodes(data=True)
        if port.get("port") and is_near_network((port["x"], port["y"]))
    }


def list_ports() -> list[dict]:
    return sorted(
        (describe_port(code) for code in get_ports()),
        key=lambda port: (port["name"], port["code"])
    )


def describe_port(code: str) -> dict:
    port = get_ports()[code]
    return {"code": code, "name": port["name"], "country": _country_name(port["cty"])}


def list_passages() -> list[dict]:
    return [{"id": key, "name": name} for key, name in PASSAGES.items()]


def find_passages_near(location: dict | None) -> list[str]:
    """Passages that an event at this location may affect."""
    if not location:
        return []

    point = (location["longitude"], location["latitude"])
    # An event in front of a passage can affect it too.
    return sorted({
        passage
        for start, end, edge in get_network().edges(data=True)
        if (passage := edge.get("passage") or edge.get("approach")) in PASSAGES
        and min(distance(point, start), distance(point, end)) <= NEAR_PASSAGE_KM
    })


def find_passage_at(position, next_point, passages: list[str]) -> str | None:
    """The one of these passages that a ship at this position is inside of."""
    for start, end, passage in _passage_edges():
        if passage not in passages or next_point not in (start, end):
            continue
        detour = distance(start, position) + distance(position, end) - distance(start, end)
        if detour < ON_LINE_KM:
            return passage
    return None


@cache
def _passage_edges() -> list[tuple]:
    return [
        (start, end, edge["passage"])
        for start, end, edge in get_network().edges(data=True)
        if edge.get("passage") in PASSAGES
    ]


def passages_too_small(too_large_for_panama: bool) -> frozenset:
    """Passages that this ship can never use, also when they are open."""
    return CLOSED_TO_LARGE_SHIPS if too_large_for_panama else frozenset()


def plan_routes(
    origin: str,
    destination: str,
    closed_passages: list[str],
    speed_knots: float,
    too_large_for_panama: bool = False,
) -> dict:
    ports = get_ports()

    if origin not in ports or destination not in ports:
        raise RouteError("Unknown port.")
    if origin == destination:
        raise RouteError("Origin and destination are the same port.")
    if not set(closed_passages) <= PASSAGES.keys():
        raise RouteError("Unknown passage.")

    start, end = (
        (ports[code]["x"], ports[code]["y"]) for code in (origin, destination)
    )
    # The usual route is the one that this ship would take without a crisis.
    too_small = passages_too_small(too_large_for_panama)
    usual = find_route(start, end, too_small)
    if usual is None:
        raise RouteError("There is no sea route between these ports.")

    closed = frozenset(closed_passages)
    is_usual_open = closed.isdisjoint(usual["passages"])
    options = find_distinct_routes(start, end, closed | too_small, MAX_ALTERNATIVES + 1)
    # The usual route is reported on its own and not again as an alternative.
    alternatives = [
        route for route in options if route["passages"] != usual["passages"]
    ]

    return {
        "usual": describe(usual, usual, speed_knots),
        "isUsualOpen": is_usual_open,
        "alternatives": [
            describe(route, usual, speed_knots)
            for route in alternatives[:MAX_ALTERNATIVES]
        ],
    }


def find_distinct_routes(start, end, closed: frozenset, limit: int) -> list[dict]:
    """Shortest routes first. Each one uses a different set of passages.

    After a route is found, every passage on it is closed in turn. The shortest
    route that this leaves is the next option.
    """
    order = count()
    queue, tried, routes, seen = [], set(), [], set()

    def add(closed_passages: frozenset):
        if closed_passages in tried:
            return
        tried.add(closed_passages)
        route = find_route(start, end, closed_passages)
        if route:
            heappush(
                queue,
                (route["distance_nm"], next(order), route, closed_passages)
            )

    add(closed)
    while queue and len(routes) < limit:
        _, _, route, closed_passages = heappop(queue)
        if route["passages"] not in seen:
            seen.add(route["passages"])
            routes.append(route)
        for passage in route["passages"] & PASSAGES.keys():
            add(closed_passages | {passage})

    return routes


def find_route(start, end, closed: frozenset) -> dict | None:
    with _network_lock, warnings.catch_warnings():
        # searoute warns when no route exists. The empty result shows that too.
        warnings.simplefilter("ignore")
        feature = searoute.searoute(
            start,
            end,
            units="naut",
            restrictions=[*NEVER_USED, *closed],
            return_passages=True,
            M=get_network(),
        )

    coordinates = feature.geometry["coordinates"]
    if not coordinates:
        return None

    # The network route starts and ends at the points nearest to the ports.
    # Straight lines connect them to the ports. Across the 180th meridian the
    # route counts on past 180 degrees, so the end point has to follow.
    first, last = coordinates[0], coordinates[-1]
    turns = round((last[0] - end[0]) / 360)
    access_nm = distance(start, first, "naut") + distance(last, end, "naut")

    return {
        "distance_nm": feature.properties["length"] + access_nm,
        "passages": frozenset(feature.properties["traversed_passages"]),
        "coordinates": [start, *coordinates, (end[0] + 360 * turns, end[1])],
    }


def describe(route: dict, usual: dict, speed_knots: float) -> dict:
    def to_days(distance_nm: float) -> float:
        return round(distance_nm / speed_knots / 24, 1)

    extra_nm = route["distance_nm"] - usual["distance_nm"]
    names = PASSAGES | CAPES

    return {
        "distanceNm": round(route["distance_nm"]),
        "days": to_days(route["distance_nm"]),
        "extraNm": round(extra_nm),
        "extraDays": to_days(extra_nm),
        "passages": [
            name for key, name in names.items() if key in route["passages"]
        ],
        "coordinates": route["coordinates"],
    }


def _country_name(raw: str) -> str:
    """The port data writes "United_arab_emirates"; show "United Arab Emirates"."""
    small_words = {"and", "of", "the"}
    words = raw.replace("_", " ").split()
    return " ".join(
        word if index > 0 and word.lower() in small_words else word[:1].upper() + word[1:]
        for index, word in enumerate(words)
    )
