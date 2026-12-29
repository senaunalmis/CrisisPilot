"""What the closure of sea passages does to the container network and to tracked shipments.

The network is every pair of the 50 busiest container ports. No AI model is
involved. Every pair counts the same, so the figures show how far a closure
reaches, not how much trade it affects.
"""
from collections import Counter
from functools import lru_cache
from heapq import heappop, heappush
from itertools import count
from statistics import median

from searoute.utils import distance

from app.services.route_service import (
    CAPES,
    NEVER_USED,
    PASSAGES,
    RouteError,
    describe_port,
    get_network,
    get_ports,
)
from app.services.shipment_service import list_shipments

SPEED_KNOTS = 14
KM_PER_NM = 1.852
MAX_LISTED_PORTS = 10

# The 50 busiest container ports of 2024 (Lloyd's List, One Hundred Container
# Ports 2025). Where the network has no point of that name, a port close by
# stands for it: Taicang for Suzhou, Qinzhou for Beibu Gulf, Tangier for
# Tanger-Med, Surabaya for Tanjung Perak.
PORTS = """
CNSHA SGSIN CNNGB CNSZX CNTAO CNCAN KRPUS CNTSN AEJEA MYPKG
NLRTM HKHKG BEANR CNXMN MYTPP USLAX MATNG CNTAC USLGB THLCH
TWKHH VNSGN CNQZH USNYC INMUN IDTPP DEHAM LKCMB VNHPH VNCMT
INNSA CNRZH CNLYG CNYIK USSAV PHMNL BRSSZ ESVLC AEAUH CNDLC
PAONX CNYNT GRPIR ESALG JPTYO DEBRV IDSUB USHOU CNDGG PABLB
""".split()


def assess_network(closed_passages: list[str]) -> dict:
    closed = frozenset(closed_passages)
    if not closed or not closed <= PASSAGES.keys():
        raise RouteError("Choose at least one known passage.")

    before, after = find_all_routes(frozenset()), find_all_routes(closed)
    used_before, used_after = Counter(), Counter()
    affected, extra_days = [], {}
    for pair, usual in before.items():
        # A route that stays open is still the shortest one.
        route = after.get(pair)
        used_before.update(usual["passages"])
        if route:
            used_after.update(route["passages"])
        if closed & usual["passages"]:
            affected.append(pair)
            if route:
                extra_nm = route["distance_nm"] - usual["distance_nm"]
                extra_days[pair] = extra_nm / SPEED_KNOTS / 24

    return {
        "closedPassages": sorted(closed),
        "speedKnots": SPEED_KNOTS,
        "portCount": len(PORTS),
        "pairs": len(before),
        "affected": len(affected),
        "withoutRoute": len(affected) - len(extra_days),
        "medianExtraDays": _median(extra_days.values()),
        "maxExtraDays": round(max(extra_days.values()), 1) if extra_days else None,
        "passages": [
            {"id": key, "name": name, "before": used_before[key], "after": used_after[key]}
            for key, name in (PASSAGES | CAPES).items()
        ],
        "ports": _rank_ports(affected, extra_days),
        "affectedPortCount": len({code for pair in affected for code in pair}),
        **_find_shipments(closed),
    }


@lru_cache(maxsize=32)
def find_all_routes(closed: frozenset) -> dict[tuple[str, str], dict]:
    """The shortest route of each pair of PORTS. A pair without a route is missing."""
    ports, network = get_ports(), get_network()
    points = {code: (ports[code]["x"], ports[code]["y"]) for code in PORTS}
    nodes = {code: network.kdtree.query(point) for code, point in points.items()}
    access_km = {code: distance(points[code], nodes[code]) for code in PORTS}

    routes = {}
    for index, origin in enumerate(PORTS):
        others = PORTS[index + 1:]
        reached = _search(network, nodes[origin], {nodes[code] for code in others}, closed)
        for code in others:
            if nodes[code] in reached:
                distance_km, passages = reached[nodes[code]]
                total_km = access_km[origin] + distance_km + access_km[code]
                routes[origin, code] = {"distance_nm": total_km / KM_PER_NM, "passages": passages}
    return routes


def _search(network, start, targets: set, closed: frozenset) -> dict:
    """Dijkstra's algorithm from one point to many, which saves a search for each pair."""
    blocked = closed.union(NEVER_USED)
    order = count()
    queue, done, missing = [(0.0, next(order), start, frozenset())], set(), set(targets)
    reached = {}
    while queue and missing:
        length, _, node, passages = heappop(queue)
        if node in done:
            continue
        done.add(node)
        if node in missing:
            missing.remove(node)
            reached[node] = (length, passages)
        for neighbor, edge in network[node].items():
            passage = edge.get("passage")
            if neighbor in done or passage in blocked:
                continue
            heappush(queue, (
                length + edge["weight"], next(order), neighbor,
                passages | {passage} if passage else passages,
            ))
    return reached


def _rank_ports(affected: list[tuple], extra_days: dict) -> list[dict]:
    """The ports that lose the most of their usual routes."""
    rows = []
    for code in {code for pair in affected for code in pair}:
        pairs = [pair for pair in affected if code in pair]
        rows.append({
            **describe_port(code),
            "affected": len(pairs),
            "withoutRoute": sum(pair not in extra_days for pair in pairs),
            "medianExtraDays": _median(extra_days[pair] for pair in pairs if pair in extra_days),
        })
    rows.sort(key=lambda row: (-row["affected"], -row["withoutRoute"], row["name"]))
    return rows[:MAX_LISTED_PORTS]


def _median(days) -> float | None:
    days = list(days)
    return round(median(days), 1) if days else None


def _find_shipments(closed: frozenset) -> dict:
    shipments = list_shipments()["shipments"]
    return {
        "shipmentCount": len(shipments),
        "shipments": [
            {
                "id": shipment["id"],
                "name": shipment["name"],
                "origin": shipment["origin"]["name"],
                "destination": shipment["destination"]["name"],
                "closedPassagesAhead": [
                    PASSAGES[passage] for passage in shipment["passagesAhead"] if passage in closed
                ],
            }
            for shipment in shipments
            if closed.intersection(shipment["passagesAhead"])
        ],
    }
