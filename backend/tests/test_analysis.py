"""Run from the backend directory: python -m unittest discover tests

No MongoDB, Elasticsearch or Gemini access is needed.
"""
import json
import logging
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

import httpx
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.models.analysis import ResponseAnalysis
from app.services import gemini_service
from app.services.dashboard_service import build_dashboard_metrics


def valid_output(**changes) -> dict:
    output = {
        "location": {"name": "Suez Canal", "latitude": 30.5, "longitude": 32.3},
        "risk_score": 85,
        "executive_summary": "Canal blocked.",
        "recommended_strategy": {"name": "Reroute", "reason": "Canal is closed."},
        "expected_outcome": {
            "delay_reduction_percent": None,
            "cost_saving_percent": None,
            "risk_reduction_percent": None,
        },
        "why_not_other_options": [],
        "top_actions": [{"priority": 1, "action": "Hold convoys", "owner": None}],
        "supply_chain_impact": {"delay_days": None, "cost_increase_percent": None},
        "recommended_hubs": [],
        "secondary_risks": [],
        "confidence_score": 40,
    }
    return output | changes


def gemini_returns(text):
    return patch.object(
        gemini_service,
        "client",
        SimpleNamespace(models=SimpleNamespace(
            generate_content=lambda **_: SimpleNamespace(text=text)
        )),
    )


class ResponseAnalysisTest(unittest.TestCase):
    def test_unknown_values_stay_null(self):
        result = ResponseAnalysis.model_validate(valid_output()).model_dump()
        self.assertIsNone(result["supply_chain_impact"]["delay_days"])

    def test_event_without_a_named_place_has_no_location(self):
        result = ResponseAnalysis.model_validate(valid_output(location=None))
        self.assertIsNone(result.location)

    def test_crisis_level_follows_risk_score(self):
        for score, level in [
            (0, "Low"), (29, "Low"), (30, "Medium"), (59, "Medium"),
            (60, "High"), (79, "High"), (80, "Critical"), (100, "Critical"),
        ]:
            result = ResponseAnalysis.model_validate(
                valid_output(risk_score=score, crisis_level="Low")
            ).model_dump()
            self.assertEqual(result["crisis_level"], level)

    def test_rejects_unusable_output(self):
        for changes in [
            {"risk_score": 101},
            {"risk_score": None},
            {"supply_chain_impact": {}},
            {"supply_chain_impact": {"delay_days": "unknown", "cost_increase_percent": None}},
            {"executive_summary": ""},
            {"location": {"name": "Suez", "latitude": 95, "longitude": 32}},
            {"location": {"name": "Suez", "latitude": None, "longitude": None}},
        ]:
            with self.subTest(changes), self.assertRaises(ValidationError):
                ResponseAnalysis.model_validate(valid_output(**changes))


class AnalyzeEndpointTest(unittest.TestCase):
    def setUp(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        for target in [
            "app.services.simulation_service.find_precedents",
            "app.services.analysis_service.EventRepository",
            "app.services.analysis_service.index_event",
        ]:
            patcher = patch(target)
            setattr(self, target.rsplit(".", 1)[1], patcher.start())
            self.addCleanup(patcher.stop)
        self.find_precedents.return_value = []
        self.api = TestClient(app)

    def analyze(self):
        return self.api.post("/api/analyze", json={"event": "Canal blocked"})

    def test_indexes_risk_score_and_not_confidence(self):
        with gemini_returns(json.dumps(valid_output())):
            response = self.analyze()
        self.assertEqual(response.status_code, 200)
        indexed = self.index_event.call_args.args[0]
        self.assertEqual(indexed["risk_score"], 85)
        self.assertEqual(indexed["crisis_level"], "Critical")

    def test_invalid_output_is_an_error_and_is_not_stored(self):
        for text in [None, "not json", "{}", json.dumps(valid_output(risk_score=500))]:
            with self.subTest(text), gemini_returns(text):
                self.assertEqual(self.analyze().status_code, 502)
        self.EventRepository.create.assert_not_called()
        self.index_event.assert_not_called()

    def test_unreachable_model_is_an_error(self):
        def fail(**_):
            raise httpx.ConnectError("secret detail")

        client = SimpleNamespace(models=SimpleNamespace(generate_content=fail))
        with patch.object(gemini_service, "client", client):
            response = self.analyze()
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("secret", response.text)

    def test_event_detail(self):
        event_id = "65a000000000000000000001"
        with patch("app.routes.analysis.EventRepository") as repository:
            repository.get_by_id.return_value = {"_id": event_id, "event_text": "x"}
            self.assertEqual(self.api.get(f"/api/events/{event_id}").json()["_id"], event_id)
            repository.get_by_id.return_value = None
            self.assertEqual(self.api.get(f"/api/events/{event_id}").status_code, 404)
        self.assertEqual(self.api.get("/api/events/not-an-id").status_code, 404)


class DashboardMetricsTest(unittest.TestCase):
    def test_uses_risk_and_ignores_records_without_it(self):
        metrics = build_dashboard_metrics([
            {"event_text": "new", "response": valid_output(risk_score=90, crisis_level="Critical")},
            {"event_text": "old", "response": {"confidence_score": 10, "crisis_level": "High"}},
        ])
        self.assertEqual(metrics["globalRiskScore"], 90)
        self.assertEqual(metrics["stabilityIndex"], 64.0)
        self.assertEqual(metrics["activeDisruptions"], 2)
        self.assertEqual(metrics["criticalAlerts"], 1)
        self.assertEqual(metrics["recentEscalations"][0]["level"], "Critical")
        self.assertEqual(metrics["activeMissions"][0]["location"], "Suez Canal")
        self.assertIsNone(metrics["activeMissions"][1]["location"])
        self.assertIsNone(metrics["activeMissions"][1]["risk"])

    def test_no_events_means_unknown_risk(self):
        self.assertIsNone(build_dashboard_metrics([])["globalRiskScore"])


if __name__ == "__main__":
    unittest.main()
