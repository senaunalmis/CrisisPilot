"""What closed sea passages do to the container network and to the tracked shipments.

No AI model is involved. Every pair of ports counts the same, so the figures
show how far a closure reaches, not how much trade it affects.
"""
from collections import Counter
from collections.abc import Iterable
from statistics import median

from app.services.container_network import PORTS, Pair, find_all_routes
from app.services.route_service import CAPES, PASSAGES, RouteError, describe_port
from app.services.shipment_service import list_shipments

SPEED_KNOTS = 14
MAX_LISTED_PORTS = 10

# The extra sailing days of each pair that loses its usual route. None: no route is left.
ExtraDays = dict[Pair, float | None]


def assess_closure(closed_passages: list[str]) -> dict:
    closed = frozenset(closed_passages)
    if not closed or not closed <= PASSAGES.keys():
        raise RouteError("Choose at least one known passage.")

    usual, remaining = find_all_routes(), find_all_routes(closed)
    extra_days = _compare(usual, remaining, closed)
    return {
        "closedPassages": sorted(closed),
        "speedKnots": SPEED_KNOTS,
        "portCount": len(PORTS),
        "pairs": len(usual),
        **_summarize(extra_days.values()),
        "maxExtraDays": max(_known(extra_days.values()), default=None),
        "passages": _count_passage_use(usual, remaining),
        "affectedPortCount": len(_ports_of(extra_days)),
        "ports": _rank_ports(extra_days),
        **_find_shipments(closed),
    }


def _compare(usual: dict[Pair, dict], remaining: dict[Pair, dict], closed: frozenset) -> ExtraDays:
    def extra_days(pair: Pair) -> float | None:
        if pair not in remaining:
            return None
        extra_nm = remaining[pair]["distance_nm"] - usual[pair]["distance_nm"]
        return round(extra_nm / SPEED_KNOTS / 24, 1)

    return {
        pair: extra_days(pair) for pair, route in usual.items() if closed & route["passages"]
    }


def _summarize(extra_days: Iterable[float | None]) -> dict:
    extra_days = list(extra_days)
    known = _known(extra_days)
    return {
        "affected": len(extra_days),
        "withoutRoute": len(extra_days) - len(known),
        "medianExtraDays": round(median(known), 1) if known else None,
    }


def _known(extra_days: Iterable[float | None]) -> list[float]:
    return [days for days in extra_days if days is not None]


def _count_passage_use(usual: dict[Pair, dict], remaining: dict[Pair, dict]) -> list[dict]:
    before, after = (
        Counter(passage for route in routes.values() for passage in route["passages"])
        for routes in (usual, remaining)
    )
    return [
        {"id": key, "name": name, "before": before[key], "after": after[key]}
        for key, name in (PASSAGES | CAPES).items()
    ]


def _rank_ports(extra_days: ExtraDays) -> list[dict]:
    """The ports that lose the most of their usual routes."""
    ports = [
        describe_port(code) | _summarize(days for pair, days in extra_days.items() if code in pair)
        for code in _ports_of(extra_days)
    ]
    ports.sort(key=lambda port: (-port["affected"], -port["withoutRoute"], port["name"]))
    return ports[:MAX_LISTED_PORTS]


def _ports_of(pairs: Iterable[Pair]) -> set[str]:
    return {code for pair in pairs for code in pair}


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
