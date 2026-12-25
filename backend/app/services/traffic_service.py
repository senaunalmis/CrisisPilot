"""Observed ship traffic through the sea passages, from IMF PortWatch.

No AI model is involved. PortWatch estimates daily transits from the signals of
ships (AIS) and updates them once a week. Ships that switch their signal off are
not counted, so a drop can look larger than it is. The averages are calculated
here; the interface has to name the sources.
"""
import json
from datetime import date, datetime, timedelta
from threading import Lock

import httpx

from app.utils.clock import utc_now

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
# The last twelve full months before the attacks in the Red Sea began. A year
# ago alone would make a passage that has been avoided for years look normal.
REFERENCE = (date(2022, 11, 1), date(2023, 10, 31))
RECENT_DAYS = 7
# 52 weeks, so that the same days of the week are compared.
YEAR_AGO = timedelta(days=364)
# From November 2023 to December 2026, no week at Gibraltar, Malacca or Sunda
# was this far below the reference.
LOW_TRAFFIC_PERCENT = -30

REFRESH_AFTER = timedelta(hours=12)
RETRY_AFTER = timedelta(minutes=5)

_lock = Lock()
_traffic: dict | None = None
_next_request_at: datetime | None = None


class TrafficError(RuntimeError):
    """PortWatch did not answer, and there is no earlier answer to show."""


def get_traffic() -> dict:
    """The current traffic. When PortWatch fails, the last answer stays; it is dated."""
    global _traffic, _next_request_at

    with _lock:
        now = utc_now()
        if _next_request_at is None or now >= _next_request_at:
            try:
                _traffic = _load_traffic()
                _next_request_at = now + REFRESH_AFTER
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
                print(f"PortWatch request failed: {type(error).__name__}")
                _next_request_at = now + RETRY_AFTER

        if _traffic is None:
            raise TrafficError("Ship traffic data is not available at the moment.")
        return _traffic


def _load_traffic() -> dict:
    latest = date.fromisoformat(_query([_statistic("max", "date", "latest")])[0]["latest"])
    recent = (latest - timedelta(days=RECENT_DAYS - 1), latest)

    now, year_ago, reference = (
        _daily_averages(*period)
        for period in (recent, tuple(day - YEAR_AGO for day in recent), REFERENCE)
    )
    return {
        "from": recent[0],
        "to": recent[1],
        "referenceFrom": REFERENCE[0],
        "referenceTo": REFERENCE[1],
        "lowTrafficPercent": LOW_TRAFFIC_PERCENT,
        "passages": {
            passage: _compare(now[port_id], reference[port_id], year_ago.get(port_id))
            for passage, port_id in CHOKEPOINTS.items()
            if port_id in now and port_id in reference
        },
    }


def _compare(per_day: float, reference: float, year_ago: float | None) -> dict:
    change = _change_percent(per_day, reference)
    return {
        "shipsPerDay": round(per_day, 1),
        "referencePerDay": round(reference, 1),
        "changePercent": change,
        "yearAgoChangePercent": _change_percent(per_day, year_ago) if year_ago else None,
        "isLow": change <= LOW_TRAFFIC_PERCENT,
    }


def _change_percent(value: float, compared_with: float) -> int:
    return round((value / compared_with - 1) * 100)


def _daily_averages(start: date, end: date) -> dict[str, float]:
    """Ships per day by chokepoint. One with missing days is left out."""
    port_ids = ", ".join(f"'{port_id}'" for port_id in CHOKEPOINTS.values())
    rows = _query(
        [_statistic("avg", "n_total", "per_day"), _statistic("count", "n_total", "days")],
        groupByFieldsForStatistics="portid",
        where=f"portid IN ({port_ids}) AND date >= DATE '{start}' AND date <= DATE '{end}'",
    )
    all_days = (end - start).days + 1
    return {row["portid"]: row["per_day"] for row in rows if row["days"] == all_days}


def _statistic(kind: str, field: str, name: str) -> dict:
    return {"statisticType": kind, "onStatisticField": field, "outStatisticFieldName": name}


def _query(statistics: list[dict], where: str = "1=1", **params) -> list[dict]:
    response = httpx.get(
        API_URL,
        params={
            "where": where,
            "outStatistics": json.dumps(statistics),
            "f": "json",
            **params,
        },
        timeout=10,
    )
    response.raise_for_status()
    # ArcGIS reports errors with status 200, and then without "features".
    return [feature["attributes"] for feature in response.json()["features"]]
