"""Answers of PortWatch are faked. No service is needed."""
import json
import os
import unittest
from datetime import timedelta
from unittest.mock import Mock, patch

import httpx

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi.testclient import TestClient

from app.main import app
from app.services import traffic_service
from app.services.route_service import PASSAGES
from app.utils.clock import utc_now

LATEST = "2026-12-20"
RECENT, YEAR_AGO, REFERENCE = "2026-12-14", "2025-12-15", "2022-11-01"


def fake_portwatch(averages, days=None):
    """Answers like the ArcGIS service. averages: first day of the period -> ships per day."""
    def get(url, params, timeout):
        if "max" in params["outStatistics"]:
            rows = [{"latest": LATEST}]
        else:
            start = next(day for day in averages if f"date >= DATE '{day}'" in params["where"])
            full = 365 if start == REFERENCE else 7
            rows = [
                {"portid": port_id, "per_day": per_day, "days": (days or {}).get(start, full)}
                for port_id, per_day in averages[start].items()
            ]
        return Mock(json=lambda: {"features": [{"attributes": row} for row in rows]})
    return Mock(side_effect=get)


SUEZ_DROP = {
    RECENT: {"chokepoint1": 40.0},
    YEAR_AGO: {"chokepoint1": 50.0},
    REFERENCE: {"chokepoint1": 80.0},
}


class TrafficTest(unittest.TestCase):
    def setUp(self):
        self.forget()
        self.addCleanup(self.forget)
        self.client = TestClient(app)

    def forget(self):
        traffic_service._traffic = None
        traffic_service._next_request_at = None

    def load(self, get):
        with patch.object(traffic_service.httpx, "get", get):
            return self.client.get("/api/routes/traffic")

    def test_compares_the_last_week_with_the_reference_and_a_year_ago(self):
        body = self.load(fake_portwatch(SUEZ_DROP)).json()
        self.assertEqual((body["from"], body["to"]), (RECENT, LATEST))
        self.assertEqual(body["passages"], {"suez": {
            "shipsPerDay": 40.0,
            "referencePerDay": 80.0,
            "changePercent": -50,
            "yearAgoChangePercent": -20,
            "isLow": True,
        }})

    def test_small_drop_is_not_low(self):
        body = self.load(fake_portwatch({**SUEZ_DROP, RECENT: {"chokepoint1": 57.0}})).json()
        self.assertFalse(body["passages"]["suez"]["isLow"])

    def test_no_ships_at_all_is_shown_as_a_full_drop(self):
        body = self.load(fake_portwatch({**SUEZ_DROP, RECENT: {"chokepoint1": 0.0}})).json()
        self.assertEqual(body["passages"]["suez"]["changePercent"], -100)

    def test_year_ago_without_ships_gives_no_comparison(self):
        body = self.load(fake_portwatch({**SUEZ_DROP, YEAR_AGO: {"chokepoint1": 0.0}})).json()
        self.assertIsNone(body["passages"]["suez"]["yearAgoChangePercent"])

    def test_week_with_missing_days_is_left_out(self):
        body = self.load(fake_portwatch(SUEZ_DROP, days={RECENT: 5})).json()
        self.assertEqual(body["passages"], {})

    def test_answer_is_kept_and_survives_a_failure(self):
        get = fake_portwatch(SUEZ_DROP)
        first = self.load(get).json()
        self.assertEqual(self.load(get).json(), first)
        self.assertEqual(get.call_count, 4)

        traffic_service._next_request_at = utc_now() - timedelta(minutes=1)
        failing = Mock(side_effect=httpx.ConnectError("offline"))
        self.assertEqual(self.load(failing).json(), first)

    def test_failure_without_earlier_answer_is_reported_and_not_repeated_at_once(self):
        failing = Mock(side_effect=httpx.ConnectError("offline"))
        self.assertEqual(self.load(failing).status_code, 503)
        self.assertEqual(self.load(failing).status_code, 503)
        self.assertEqual(failing.call_count, 1)

    def test_error_answer_with_status_200_is_a_failure(self):
        answer = Mock(json=lambda: {"error": {"code": 400}})
        self.assertEqual(self.load(Mock(return_value=answer)).status_code, 503)

    def test_chokepoints_belong_to_known_passages(self):
        self.assertLessEqual(traffic_service.CHOKEPOINTS.keys(), PASSAGES.keys())

    def test_request_asks_for_averages_only(self):
        get = fake_portwatch(SUEZ_DROP)
        self.load(get)
        for call in get.call_args_list:
            self.assertTrue(json.loads(call.kwargs["params"]["outStatistics"]))


if __name__ == "__main__":
    unittest.main()
