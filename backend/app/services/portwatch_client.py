"""Requests daily ship transits from the public API of IMF PortWatch."""
import json
from datetime import date, timedelta

import httpx

API_URL = (
    "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
    "Daily_Chokepoints_Data/FeatureServer/0/query"
)
# PortWatch has no data for the Dardanelles.
CHOKEPOINTS = {
    "suez": "chokepoint1",
    "panama": "chokepoint2",
    "bosporus": "chokepoint3",
    "babalmandab": "chokepoint4",
    "malacca": "chokepoint5",
    "ormuz": "chokepoint6",
    "gibraltar": "chokepoint8",
    "sunda": "chokepoint19",
}
_IS_CHOKEPOINT = "portid IN ({})".format(", ".join(f"'{port_id}'" for port_id in CHOKEPOINTS.values()))
RECENT_DAYS = 7
REQUEST_TIMEOUT_SECONDS = 8


class PortWatchError(RuntimeError):
    """PortWatch answered with an error."""


def load_latest_week() -> tuple[date, date, dict[str, float]]:
    """The newest week, and its ships per day by chokepoint.

    During an update the newest days can be missing for some chokepoints. The
    week then ends up to a week earlier, where most of them are complete.
    """
    rows = query(
        where=f"{_IS_CHOKEPOINT} AND n_total IS NOT NULL",
        outFields="portid,date,n_total",
        orderByFields="date DESC",
        resultRecordCount=len(CHOKEPOINTS) * RECENT_DAYS * 2,
    )
    ships = {(row["portid"], date.fromisoformat(row["date"])): row["n_total"] for row in rows}
    newest = max(day for _, day in ships)

    def averages_until(end: date) -> dict[str, float]:
        days = [end - timedelta(days=back) for back in range(RECENT_DAYS)]
        return {
            port_id: sum(ships[port_id, day] for day in days) / RECENT_DAYS
            for port_id in CHOKEPOINTS.values()
            if all((port_id, day) in ships for day in days)
        }

    weeks = {
        end: averages_until(end)
        for end in (newest - timedelta(days=back) for back in range(RECENT_DAYS + 1))
    }
    end = max(weeks, key=lambda day: (len(weeks[day]), day))
    return end - timedelta(days=RECENT_DAYS - 1), end, weeks[end]


def load_daily_averages(start: date, end: date) -> dict[str, float]:
    """Ships per day by chokepoint. One with missing days is left out."""
    rows = query(
        where=f"{_IS_CHOKEPOINT} AND date >= DATE '{start}' AND date <= DATE '{end}'",
        outStatistics=json.dumps([
            statistic("avg", "n_total", "per_day"),
            statistic("count", "n_total", "days"),
        ]),
        groupByFieldsForStatistics="portid",
    )
    all_days = (end - start).days + 1
    return {row["portid"]: row["per_day"] for row in rows if row["days"] == all_days}


def statistic(kind: str, field: str, name: str) -> dict:
    return {"statisticType": kind, "onStatisticField": field, "outStatisticFieldName": name}


def query(**params) -> list[dict]:
    response = httpx.get(
        API_URL,
        params={"returnGeometry": "false", "f": "json", **params},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    body = response.json()
    # ArcGIS reports errors with status 200, for example 429 for too many requests.
    if "error" in body:
        raise PortWatchError(f"PortWatch answered with error {body['error'].get('code')}.")
    return [feature["attributes"] for feature in body["features"]]
