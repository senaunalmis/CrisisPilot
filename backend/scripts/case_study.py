"""Compares the routes that the planner proposes with what ships did in real crises.

Two parts are put side by side:

    planner   all pairs of the 50 busiest container ports, before and after the
              passage is closed. Every pair counts the same.
    observed  ships per day in IMF PortWatch, during the crisis and in the same
              months a year earlier.

The periods were not chosen by the result. For the Red Sea it is the one of the
IMF's own analysis (7 March 2024), for Hormuz the peak named by Goharbakhsh et
al. (2026, doi 10.3390/su18189534).

Run from the backend directory, with an internet connection:

    python -m scripts.case_study

It takes one to two minutes. No AI model is involved. The routes are written to eval_results/case_study/.
"""
import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import date
from itertools import combinations
from pathlib import Path
from statistics import median

from app.services.route_service import CAPES, PASSAGES, get_ports, plan_routes
from app.services.traffic_service import CHOKEPOINTS, _query, _statistic

RESULTS_DIR = Path(__file__).resolve().parent.parent / "eval_results" / "case_study"
SPEED_KNOTS = 14
NAMES = PASSAGES | CAPES
CAPE = CAPES["south_africa"]
PANAMA = PASSAGES["panama"]
PROCESSES = 6
EUROPE = ("BE", "DE", "ES", "GR", "NL")
OBSERVED = CHOKEPOINTS | {"south_africa": "chokepoint7"}
MEASURES = {"n_total": "all ships", "n_container": "container ships", "capacity": "capacity"}

# The 50 busiest container ports of 2024. Where the network has no point of
# that name, a port close by stands for it: Taicang for Suzhou, Qinzhou for
# Beibu Gulf, Tangier for Tanger-Med, Surabaya for Tanjung Perak.
PORTS = """
CNSHA SGSIN CNNGB CNSZX CNTAO CNCAN KRPUS CNTSN AEJEA MYPKG
NLRTM HKHKG BEANR CNXMN MYTPP USLAX MATNG CNTAC USLGB THLCH
TWKHH VNSGN CNQZH USNYC INMUN IDTPP DEHAM LKCMB VNHPH VNCMT
INNSA CNRZH CNLYG CNYIK USSAV PHMNL BRSSZ ESVLC AEAUH CNDLC
PAONX CNYNT GRPIR ESALG JPTYO DEBRV IDSUB USHOU CNDGG PABLB
""".split()


@dataclass(frozen=True)
class Case:
    name: str
    closures: tuple[tuple[str, ...], ...]
    during: tuple[date, date]
    before: tuple[date, date]


CASES = {
    "red_sea": Case(
        "Red Sea attacks",
        # The drought at Panama was known when the attacks began. The second
        # closure shows what changes when a person adds that knowledge.
        (("babalmandab",), ("babalmandab", "panama")),
        during=(date(2024, 1, 1), date(2024, 2, 29)),
        before=(date(2023, 1, 1), date(2023, 2, 28)),
    ),
    "hormuz": Case(
        "Closure of the Strait of Hormuz",
        (("ormuz",),),
        during=(date(2026, 3, 1), date(2026, 5, 31)),
        before=(date(2025, 3, 1), date(2025, 5, 31)),
    ),
}


def plan_pair(origin: str, destination: str, closed: tuple[str, ...]) -> dict:
    """The usual route of a pair and, if that is closed, the options in order."""
    plan = plan_routes(origin, destination, list(closed), SPEED_KNOTS)
    return {
        "origin": origin,
        "destination": destination,
        "usual": plan["usual"],
        "options": [plan["usual"]] if plan["isUsualOpen"] else plan["alternatives"],
        "affected": not plan["isUsualOpen"],
    }


def plan_all(closed: tuple[str, ...], pool: ProcessPoolExecutor) -> list[dict]:
    pairs = list(combinations(PORTS, 2))
    origins, destinations = zip(*pairs)
    return list(pool.map(plan_pair, origins, destinations, [closed] * len(pairs), chunksize=25))


def summarize(rows: list[dict]) -> dict:
    affected = [row for row in rows if row["affected"]]
    with_route = [row for row in affected if row["options"]]
    first = [row["options"][0] for row in with_route]
    via_panama = [row for row in with_route if PANAMA in row["options"][0]["passages"]]
    return {
        "pairs": len(rows),
        "affected": len(affected),
        "no_route": len(affected) - len(first),
        "first_via_cape": sum(CAPE in route["passages"] for route in first),
        "first_via_panama": len(via_panama),
        "first_via_panama_to_europe": sum(
            any(row[end].startswith(EUROPE) for end in ("origin", "destination")) for row in via_panama
        ),
        "cape_among_options": sum(
            any(CAPE in route["passages"] for route in row["options"]) for row in affected
        ),
        "median_extra_days": median(route["extraDays"] for route in first) if first else None,
        "median_extra_days_cape": _median_cape(affected),
    }


def _median_cape(affected: list[dict]) -> float | None:
    """The first option around the Cape of each pair that has one."""
    days = [
        next(route["extraDays"] for route in row["options"] if CAPE in route["passages"])
        for row in affected
        if any(CAPE in route["passages"] for route in row["options"])
    ]
    return median(days) if days else None


def count_usage(rows: list[dict]) -> dict[str, tuple[int, int]]:
    """For each passage, the pairs that use it before and after the closure."""
    before, after = Counter(), Counter()
    for row in rows:
        before.update(row["usual"]["passages"])
        if row["options"]:
            after.update(row["options"][0]["passages"])
    return {key: (before[name], after[name]) for key, name in NAMES.items()}


def load_averages(start: date, end: date) -> dict[str, dict[str, float]]:
    """Daily averages by passage. Missing days would make them wrong."""
    port_ids = ", ".join(f"'{port_id}'" for port_id in OBSERVED.values())
    rows = _query(
        where=f"portid IN ({port_ids}) AND date >= DATE '{start}' AND date <= DATE '{end}'",
        outStatistics=json.dumps([
            *(_statistic("avg", field, field) for field in MEASURES),
            _statistic("count", "n_total", "days"),
        ]),
        groupByFieldsForStatistics="portid",
    )
    by_port_id = {row["portid"]: row for row in rows}
    days = (end - start).days + 1
    incomplete = [
        passage for passage, port_id in OBSERVED.items()
        if by_port_id.get(port_id, {}).get("days") != days
    ]
    if incomplete:
        raise ValueError(f"PortWatch has missing days for {incomplete} from {start} to {end}.")
    return {passage: by_port_id[port_id] for passage, port_id in OBSERVED.items()}


def percent(before: float, after: float) -> str:
    return f"{(after / before - 1) * 100:+.0f}%" if before else "n/a"


def write_routes(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["origin", "destination", "usual", "usual_nm", "option", "via", "nm", "extra_days"])
        for row in rows:
            if not row["affected"]:
                continue
            for number, route in enumerate(row["options"], start=1):
                writer.writerow([
                    row["origin"], row["destination"], "; ".join(row["usual"]["passages"]),
                    row["usual"]["distanceNm"], number, "; ".join(route["passages"]),
                    route["distanceNm"], route["extraDays"],
                ])
            if not row["options"]:
                writer.writerow([
                    row["origin"], row["destination"], "; ".join(row["usual"]["passages"]),
                    row["usual"]["distanceNm"], "", "no sea route", "", "",
                ])


def report(key: str, pool: ProcessPoolExecutor):
    case = CASES[key]
    print(f"\n=== {case.name} ===")
    usages = []
    for closed in case.closures:
        rows = plan_all(closed, pool)
        usages.append(count_usage(rows))
        write_routes(RESULTS_DIR / f"{key}_{'_'.join(closed)}.csv", rows)
        print(f"\nPlanner, closed: {', '.join(PASSAGES[passage] for passage in closed)}")
        for name, value in summarize(rows).items():
            print(f"  {name}: {value}")
        if "panama" in closed:
            # searoute counts the approaches to the canal as part of it.
            print("  The ports at the canal (PAONX, PABLB) lose every route here. In reality they do not.")

    before, during = load_averages(*case.before), load_averages(*case.during)
    print(f"\nObserved {case.during[0]} to {case.during[1]}, against {case.before[0]} to {case.before[1]}")
    header = [f"planner {number}" for number in range(1, len(usages) + 1)]
    print(f"  {'passage':<22}" + "".join(f"{text:>24}" for text in [*header, *MEASURES.values()]))
    for passage, name in NAMES.items():
        cells = []
        for usage in usages:
            old, new = usage[passage]
            cells.append(f"{old} > {new} ({percent(old, new)})")
        for field in MEASURES:
            if passage not in OBSERVED:
                cells.append("no data")
                continue
            old, new = before[passage][field], during[passage][field]
            size = "" if field == "capacity" else f"{old:.1f} > {new:.1f} "
            cells.append(f"{size}({percent(old, new)})")
        print(f"  {name:<22}" + "".join(f"{cell:>24}" for cell in cells))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", choices=CASES, help="only this one")
    key = parser.parse_args().case

    unknown = set(PORTS) - get_ports().keys()
    if unknown:
        raise SystemExit(f"Unknown ports: {sorted(unknown)}")
    with ProcessPoolExecutor(PROCESSES) as pool:
        for name in [key] if key else CASES:
            report(name, pool)
    print("\nSources: Kpler; UN Global Platform; IMF PortWatch (portwatch.imf.org). Averages calculated by the authors.")


if __name__ == "__main__":
    main()
