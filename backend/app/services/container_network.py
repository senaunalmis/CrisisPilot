"""The shortest sea routes between the busiest container ports, with or without closed passages.

It gives the same routes as the Route Planner, but searches from one port to
many at once, so that all pairs take seconds and not minutes.
"""
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations, count
from math import inf
from threading import RLock

from searoute.utils import distance

from app.services.route_service import NEVER_USED, get_network, get_ports

KM_PER_NM = 1.852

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

Pair = tuple[str, str]

# Requests that need the same routes wait for one calculation and share it.
_calculation_lock = RLock()


def find_all_routes(closed: frozenset = frozenset()) -> dict[Pair, dict]:
    """The shortest route of each pair of PORTS. A pair without a route is missing."""
    with _calculation_lock:
        return _calculate_routes(closed)


@lru_cache(maxsize=64)
def _calculate_routes(closed: frozenset) -> dict[Pair, dict]:
    if not closed:
        return _search_pairs(list(combinations(PORTS, 2)), closed)

    usual = _calculate_routes(frozenset())
    # A route that stays open is still the shortest one.
    still_open = {pair: route for pair, route in usual.items() if closed.isdisjoint(route["passages"])}
    return still_open | _search_pairs([pair for pair in usual if pair not in still_open], closed)


def _search_pairs(pairs: list[Pair], closed: frozenset) -> dict[Pair, dict]:
    destinations: dict[str, list[str]] = {}
    for origin, destination in pairs:
        destinations.setdefault(origin, []).append(destination)

    routes = {}
    for origin, codes in destinations.items():
        start, start_access_km = _enter_network(origin)
        ends = {code: _enter_network(code) for code in codes}
        reached = _search(start, {node for node, _ in ends.values()}, closed)
        for code, (node, access_km) in ends.items():
            if node in reached:
                sailed_km, passages = reached[node]
                total_km = start_access_km + sailed_km + access_km
                routes[origin, code] = {"distance_nm": total_km / KM_PER_NM, "passages": passages}
    return routes


@lru_cache(maxsize=None)
def _enter_network(code: str) -> tuple[tuple, float]:
    """The point of the network nearest to the port, and the distance to it."""
    port = get_ports()[code]
    point = (port["x"], port["y"])
    node = get_network().kdtree.query(point)
    return node, distance(point, node)


@lru_cache(maxsize=None)
def _get_connections() -> dict[tuple, list[tuple]]:
    """Neighbor, kilometres and passage of each line. Much quicker to read than the network itself."""
    network = get_network()
    return {
        node: [
            (neighbor, edge["weight"], edge.get("passage"))
            for neighbor, edge in network[node].items()
            if edge.get("passage") not in NEVER_USED
        ]
        for node in network.nodes()
    }


def _search(start: tuple, targets: set, closed: frozenset) -> dict[tuple, tuple[float, frozenset]]:
    """Dijkstra's algorithm. Kilometres and passages from the start to each target."""
    connections = _get_connections()
    order = count()
    queue, done, reached = [(0.0, next(order), start, frozenset())], set(), {}
    shortest_km = {start: 0.0}
    while queue and len(reached) < len(targets):
        sailed_km, _, node, passages = heappop(queue)
        if node in done:
            continue
        done.add(node)
        if node in targets:
            reached[node] = (sailed_km, passages)
        for neighbor, length_km, passage in connections[node]:
            total_km = sailed_km + length_km
            if passage in closed or total_km >= shortest_km.get(neighbor, inf):
                continue
            shortest_km[neighbor] = total_km
            heappush(queue, (
                total_km, next(order), neighbor, passages | {passage} if passage else passages,
            ))
    return reached
