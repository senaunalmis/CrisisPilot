"""Answers of PortWatch are faked. No service is needed."""
import os
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch

import httpx

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi.testclient import TestClient

from app.main import app
from app.services import traffic_service, traffic_store
from app.services.route_service import PASSAGES
from app.services.traffic_service import CHOKEPOINTS
from app.utils.clock import utc_now

LATEST = date(2026, 12, 20)
SUEZ = CHOKEPOINTS["suez"]
ALL = CHOKEPOINTS.values()


def answer(rows):
    return Mock(json=lambda: {"features": [{"attributes": row} for row in rows]})


def fake_portwatch(recent=40, year_ago=50, reference=80, ports=ALL, missing=(), latest=LATEST):
    """Answers like the ArcGIS service. missing: (port id, days before the latest day)."""
    averages = {
        "date >= DATE '2025-12-15' AND date <= DATE '2025-12-21'": (year_ago, 7),
        "date >= DATE '2022-11-01' AND date <= DATE '2023-10-31'": (reference, 365),
    }

    def get(url, params, timeout):
        if "outStatistics" not in params:
            return answer([
                {"portid": port, "date": str(latest - timedelta(days=back)), "n_total": recent}
                for back in range(14) for port in ports if (port, back) not in missing
            ])
        for period, (per_day, days) in averages.items():
            if period in params["where"]:
                return answer([{"portid": port, "per_day": per_day, "days": days} for port in ports])
        # Another week a year ago
        return answer([{"portid": port, "per_day": year_ago, "days": 7} for port in ports])
    return Mock(side_effect=get)


OFFLINE = httpx.ConnectError("offline")


class TrafficTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store_file = Path(folder.name) / "cache" / "portwatch.json"
        patcher = patch.object(traffic_store, "STORE_FILE", self.store_file)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.restart()
        self.addCleanup(self.restart)
        self.client = TestClient(app)

    def restart(self):
        """Only what is in the file is left."""
        self.finish_refresh()
        traffic_service._is_restored = False
        traffic_service._traffic = None
        traffic_service._next_request_at = None

    def finish_refresh(self):
        refresh = traffic_service._refresh
        if refresh:
            refresh.result(timeout=5)

    def make_due(self):
        traffic_service._next_request_at = utc_now() - timedelta(minutes=1)

    def load(self, get):
        with patch.object(traffic_service.httpx, "get", get):
            response = self.client.get("/api/routes/traffic")
            self.finish_refresh()
        return response

    def load_days_later(self, days, get):
        later = utc_now() + timedelta(days=days)
        with patch.object(traffic_service, "utc_now", return_value=later):
            return self.load(get).json()

    def wait_until_next_request(self):
        return traffic_service._next_request_at - utc_now()

    def test_compares_the_last_week_with_the_reference_and_a_year_ago(self):
        body = self.load(fake_portwatch()).json()
        self.assertEqual((body["from"], body["to"]), ("2026-12-14", "2026-12-20"))
        self.assertEqual(body["passages"].keys(), CHOKEPOINTS.keys())
        self.assertEqual(body["passages"]["suez"], {
            "shipsPerDay": 40.0,
            "referencePerDay": 80.0,
            "changePercent": -50,
            "yearAgoChangePercent": -20,
            "isLow": True,
        })

    def test_small_drop_is_not_low(self):
        body = self.load(fake_portwatch(recent=57)).json()
        self.assertFalse(body["passages"]["suez"]["isLow"])

    def test_no_ships_at_all_is_shown_as_a_full_drop(self):
        body = self.load(fake_portwatch(recent=0)).json()
        self.assertEqual(body["passages"]["suez"]["changePercent"], -100)

    def test_year_ago_without_ships_gives_no_comparison(self):
        body = self.load(fake_portwatch(year_ago=0)).json()
        self.assertIsNone(body["passages"]["suez"]["yearAgoChangePercent"])

    def test_answer_is_kept_and_survives_a_failure(self):
        get = fake_portwatch()
        first = self.load(get).json()
        self.assertEqual(self.load(get).json(), first)
        self.assertEqual(get.call_count, 3)

        self.make_due()
        self.assertEqual(self.load(Mock(side_effect=OFFLINE)).json(), first)
        self.assertEqual(self.load(get).json(), first)

    def test_answer_survives_a_restart(self):
        first = self.load(fake_portwatch()).json()
        self.restart()
        failing = Mock(side_effect=OFFLINE)
        self.assertEqual(self.load(failing).json(), first)
        # It was received a moment ago, so PortWatch is not asked again.
        failing.assert_not_called()

    def test_old_answer_is_marked_until_a_new_one_arrives(self):
        first = self.load(fake_portwatch()).json()
        self.assertFalse(first["isOutdated"])
        self.restart()
        old = self.load_days_later(3, Mock(side_effect=OFFLINE))
        self.assertEqual(old, {**first, "isOutdated": True})

        self.restart()
        renewed = self.load_days_later(3, fake_portwatch(recent=60))
        self.assertFalse(renewed["isOutdated"])
        self.assertEqual(renewed["passages"]["suez"]["shipsPerDay"], 60)

    def test_unreadable_file_is_ignored(self):
        self.store_file.parent.mkdir()
        for content in ("", "[]", "{}", '{"from": "2026"}'):
            with self.subTest(content=content):
                self.store_file.write_text(content)
                self.restart()
                traffic_service._next_request_at = None
                self.assertEqual(self.load(fake_portwatch()).status_code, 200)

    def test_answer_is_shown_even_if_it_cannot_be_saved(self):
        with patch.object(traffic_store.os, "replace", side_effect=PermissionError):
            self.assertEqual(self.load(fake_portwatch()).status_code, 200)

    def test_earlier_answer_does_not_wait_for_a_slow_refresh(self):
        first = self.load(fake_portwatch()).json()
        self.make_due()
        release, newer = Event(), fake_portwatch(recent=60)

        def slow_get(url, params, timeout):
            release.wait(5)
            return newer(url, params=params, timeout=timeout)

        slow = Mock(side_effect=slow_get)
        with patch.object(traffic_service.httpx, "get", slow):
            started = time.monotonic()
            for _ in range(3):
                self.assertEqual(self.client.get("/api/routes/traffic").json(), first)
            self.assertLess(time.monotonic() - started, 2)
            release.set()
            self.finish_refresh()
            renewed = self.client.get("/api/routes/traffic").json()
        self.assertEqual(renewed["passages"]["suez"]["shipsPerDay"], 60)
        # Three visitors led to one refresh.
        self.assertEqual(slow.call_count, 3)

    def test_first_answer_is_not_waited_for_too_long(self):
        release = Event()

        def slow_get(url, params, timeout):
            release.wait(5)
            raise OFFLINE

        with (
            patch.object(traffic_service, "FIRST_ANSWER_WAIT_SECONDS", 0.05),
            patch.object(traffic_service.httpx, "get", Mock(side_effect=slow_get)),
        ):
            self.assertEqual(self.client.get("/api/routes/traffic").status_code, 503)
            release.set()
            self.finish_refresh()

    def test_failure_without_earlier_answer_is_reported_and_not_repeated_at_once(self):
        failing = Mock(side_effect=OFFLINE)
        self.assertEqual(self.load(failing).status_code, 503)
        calls = failing.call_count
        self.assertEqual(self.load(failing).status_code, 503)
        self.assertEqual(failing.call_count, calls)

    def test_error_answer_with_status_200_is_a_failure(self):
        error = Mock(json=lambda: {"error": {"code": 400}})
        self.assertEqual(self.load(Mock(return_value=error)).status_code, 503)

    def test_week_ends_earlier_when_the_newest_day_is_incomplete(self):
        missing = {(port, back) for port in list(ALL)[1:] for back in (0, 1)}
        body = self.load(fake_portwatch(missing=missing)).json()
        self.assertEqual((body["from"], body["to"]), ("2026-12-12", "2026-12-18"))
        self.assertEqual(body["passages"].keys(), CHOKEPOINTS.keys())

    def test_passage_without_a_complete_week_is_left_out_and_asked_for_again_soon(self):
        missing = {(SUEZ, back) for back in range(14)}
        body = self.load(fake_portwatch(missing=missing)).json()
        self.assertEqual(body["to"], "2026-12-20")
        self.assertEqual(body["passages"].keys(), CHOKEPOINTS.keys() - {"suez"})
        self.assertLessEqual(self.wait_until_next_request(), traffic_service.RETRY_AFTER)

    def test_incomplete_answer_does_not_replace_a_complete_one(self):
        first = self.load(fake_portwatch()).json()
        for incomplete in (fake_portwatch(ports=[SUEZ]), fake_portwatch(ports=[])):
            self.make_due()
            self.load(incomplete)
            self.assertLessEqual(self.wait_until_next_request(), traffic_service.RETRY_AFTER)
            self.assertEqual(self.load(incomplete).json(), first)

    def test_chokepoints_belong_to_known_passages(self):
        self.assertLessEqual(CHOKEPOINTS.keys(), PASSAGES.keys())


if __name__ == "__main__":
    unittest.main()
