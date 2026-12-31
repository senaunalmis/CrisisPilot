"""Observed ship traffic through the sea passages, from IMF PortWatch.

No AI model is involved. PortWatch estimates daily transits from the signals of
ships (AIS) and updates them once a week. Ships that switch their signal off are
not counted, so a drop can look larger than it is. The averages are calculated
here; the interface has to name the sources.
"""
import logging
from concurrent.futures import Future, ThreadPoolExecutor, wait
from datetime import date, datetime, timedelta
from threading import Lock

from app.services.portwatch_client import (
    CHOKEPOINTS,
    load_daily_averages,
    load_latest_week,
)
from app.services.traffic_store import load_report, save_report
from app.utils.clock import utc_now

logger = logging.getLogger(__name__)

# The last twelve full months before the attacks in the Red Sea began. A year
# ago alone would make a passage that has been avoided for years look normal.
REFERENCE = (date(2022, 11, 1), date(2023, 10, 31))
# 52 weeks, so that the same days of the week are compared.
YEAR_AGO = timedelta(days=364)
# From November 2023 to December 2026, no week at Gibraltar, Malacca or Sunda
# was this far below the reference.
LOW_TRAFFIC_PERCENT = -30

REFRESH_AFTER = timedelta(hours=12)
RETRY_AFTER = timedelta(minutes=5)
# Later than that, the interface says when the figures were received.
OUTDATED_AFTER = timedelta(days=1)
# The browser gives up after 10 seconds.
FIRST_ANSWER_WAIT_SECONDS = 8

_lock = Lock()
_refresher = ThreadPoolExecutor(max_workers=1, thread_name_prefix="portwatch")
_refresh: Future | None = None
_traffic: dict | None = None
_is_restored = False
_next_request_at: datetime | None = None


class TrafficError(RuntimeError):
    """There is no answer of PortWatch to show, or not yet."""


def get_traffic() -> dict:
    """The last answer of PortWatch, which is dated. It is renewed in the background.

    Only a first or an outdated answer is waited for, and not for long.
    """
    global _refresh

    with _lock:
        _restore_traffic()
        is_due = _next_request_at is None or utc_now() >= _next_request_at
        if _refresh is None and is_due:
            _refresh = _refresher.submit(_refresh_traffic)
        traffic, refresh = _traffic, _refresh

    if refresh is not None and (traffic is None or _is_outdated(traffic)):
        wait([refresh], timeout=FIRST_ANSWER_WAIT_SECONDS)
        traffic = _traffic
    if traffic is None:
        raise TrafficError("Ship traffic data is not available at the moment.")
    return {**traffic, "isOutdated": _is_outdated(traffic)}


def _is_outdated(traffic: dict) -> bool:
    return utc_now() - traffic["receivedAt"] > OUTDATED_AFTER


def _restore_traffic():
    """Continues with the report that was saved before the last restart."""
    global _is_restored, _traffic, _next_request_at

    if _is_restored:
        return
    _is_restored = True
    _traffic = load_report()
    if _traffic and _is_complete(_traffic):
        _next_request_at = min(_traffic["receivedAt"], utc_now()) + REFRESH_AFTER


def _refresh_traffic():
    global _refresh, _traffic, _next_request_at

    loaded, retry_after = None, RETRY_AFTER
    try:
        loaded = _load_traffic()
    # Whatever goes wrong, the next request has to be able to try again.
    except Exception as error:
        logger.warning("PortWatch request failed: %s: %s", type(error).__name__, error)

    with _lock:
        if loaded and not _is_poorer(loaded, _traffic):
            _traffic = loaded
            save_report(loaded)
            if _is_complete(loaded):
                retry_after = REFRESH_AFTER
        _next_request_at = utc_now() + retry_after
        _refresh = None


def _is_complete(traffic: dict) -> bool:
    return traffic["passages"].keys() == CHOKEPOINTS.keys()


def _is_poorer(loaded: dict, earlier: dict | None) -> bool:
    """Whether an answer has fewer passages than the earlier one, and no newer days."""
    return (
        earlier is not None
        and loaded["to"] <= earlier["to"]
        and len(loaded["passages"]) < len(earlier["passages"])
    )


def _load_traffic() -> dict:
    with ThreadPoolExecutor(max_workers=2) as pool:
        reference_request = pool.submit(load_daily_averages, *REFERENCE)
        start, end, now = load_latest_week()
        year_ago = load_daily_averages(start - YEAR_AGO, end - YEAR_AGO)
        reference = reference_request.result()

    passages = {
        passage: _compare(now[port_id], reference[port_id], year_ago.get(port_id))
        for passage, port_id in CHOKEPOINTS.items()
        if port_id in now and port_id in reference
    }
    if not passages:
        raise ValueError("PortWatch returned no complete week.")
    return {
        "receivedAt": utc_now(),
        "from": start,
        "to": end,
        "referenceFrom": REFERENCE[0],
        "referenceTo": REFERENCE[1],
        "lowTrafficPercent": LOW_TRAFFIC_PERCENT,
        "passages": passages,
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
