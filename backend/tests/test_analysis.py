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
from pydantic import ValidationError

from app.config.settings import settings
from app.models.analysis import ResponseAnalysis
from app.services import evren_client, gemini_service
from app.services.dashboard_service import build_dashboard_metrics
from app.services.elasticsearch_service import search_events
from app.services.grounding_service import ground_analysis
from tests.signed_in import signed_in_client


def course(name, *claims) -> dict:
    return {
        "name": name,
        "description": f"{name} the convoys.",
        "advantages": ["Keeps supplies moving"],
        "disadvantages": [f"{name} costs time"],
        "risk": "Medium",
        "claims": list(claims),
    }


def valid_output(**changes) -> dict:
    output = {
        "location": {"name": "Suez Canal", "latitude": 30.5, "longitude": 32.3},
        "risk_score": 85,
        "executive_summary": "Canal blocked.",
        "key_facts": [{"statement": "The canal is blocked.", "sources": ["EVENT"]}],
        "courses_of_action": [course("Reroute"), course("Wait"), course("Airlift")],
        "recommended_course": 1,
        "recommendation_reason": "Canal is closed.",
        "expected_outcome": {
            "delay_reduction_percent": None,
            "cost_saving_percent": None,
            "risk_reduction_percent": None,
        },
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

    def test_recommended_course_keeps_the_earlier_shape(self):
        result = ResponseAnalysis.model_validate(valid_output(recommended_course=2)).model_dump()
        self.assertEqual(result["recommended_strategy"]["name"], "Wait")
        self.assertEqual(result["recommended_strategy"]["reason"], "Canal is closed.")
        self.assertEqual(len(result["why_not_other_options"]), 2)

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
            {"courses_of_action": [course("Reroute"), course("Wait")]},
            {"recommended_course": 4},
            {"key_facts": [{"statement": "x"}]},
            {"location": {"name": "Suez", "latitude": 95, "longitude": 32}},
            {"location": {"name": "Suez", "latitude": None, "longitude": None}},
        ]:
            with self.subTest(changes), self.assertRaises(ValidationError):
                ResponseAnalysis.model_validate(valid_output(**changes))


class GroundingTest(unittest.TestCase):
    def test_each_claim_is_checked_against_the_given_sources(self):
        analysis = ResponseAnalysis.model_validate(valid_output(
            key_facts=[
                {"statement": "From the report", "sources": ["EVENT"]},
                {"statement": "From a past event", "sources": ["EVT-001"]},
                {"statement": "Nobody said this", "sources": []},
            ],
            courses_of_action=[
                course("Reroute", {"statement": "Invented", "sources": ["EVT-999", "EVENT"]}),
                course("Wait"),
                course("Airlift"),
            ],
        ))
        result = ground_analysis(analysis, ["EVT-001"])

        statuses = [claim["status"] for claim in result["key_facts"]]
        self.assertEqual(statuses, ["supported", "supported", "assumption"])
        invented = result["courses_of_action"][0]["claims"][0]
        self.assertEqual(invented["status"], "invalid")
        self.assertEqual(invented["invalid_sources"], ["EVT-999"])
        self.assertEqual(
            result["grounding"],
            {"claims": 4, "supported": 2, "assumption": 1, "invalid": 1, "rate": 0.5},
        )

    def test_past_event_not_given_to_the_model_is_invalid(self):
        analysis = ResponseAnalysis.model_validate(valid_output(
            key_facts=[{"statement": "x", "sources": ["EVT-001"]}]
        ))
        self.assertEqual(ground_analysis(analysis, [])["key_facts"][0]["status"], "invalid")

    def test_no_claims_means_no_rate(self):
        analysis = ResponseAnalysis.model_validate(valid_output(key_facts=[]))
        self.assertIsNone(ground_analysis(analysis, [])["grounding"]["rate"])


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
        # These tests answer as Gemini, whatever the developer's .env chooses.
        for name, value in [("llm_provider", "gemini"), ("gemini_model", "gemini-3.8-flash")]:
            patcher = patch.object(settings, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.api = signed_in_client()

    def analyze(self):
        return self.api.post("/api/analyze", json={"event": "Canal blocked"})

    def test_indexes_risk_score_and_not_confidence(self):
        with gemini_returns(json.dumps(valid_output())):
            response = self.analyze()
        self.assertEqual(response.status_code, 200)
        indexed = self.index_event.call_args.args[0]
        self.assertEqual(indexed["risk_score"], 85)
        self.assertEqual(indexed["crisis_level"], "Critical")

    def test_stores_grounding_and_the_precedents_used(self):
        with gemini_returns(json.dumps(valid_output())):
            response = self.analyze()
        self.assertEqual(response.json()["grounding"]["rate"], 1.0)
        stored = self.EventRepository.create.call_args.args[0]["response"]
        self.assertEqual(stored["precedents"], [])
        self.assertEqual(stored["model"], "gemini-3.8-flash")
        self.assertEqual(stored["key_facts"][0]["status"], "supported")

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

    def evren_answers(self, *answers):
        """Analyses go to EVREN, which gives these responses in turn."""
        request = httpx.Request("POST", "https://evren.test/chat/completions")
        responses = [
            answer if isinstance(answer, Exception) else httpx.Response(answer[0], json=answer[1], request=request)
            for answer in answers
        ]
        for name, value in [("llm_provider", "evren"), ("evren_model", "gemma-4-31b"), ("evren_thinking", True)]:
            patcher = patch.object(settings, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        # Only the module of the client: the threads of MongoDB sleep too.
        clock = patch.object(evren_client, "time")
        self.sleep = clock.start().sleep
        self.addCleanup(clock.stop)
        post = patch.object(evren_client.httpx, "post", side_effect=responses)
        self.post = post.start()
        self.addCleanup(post.stop)

    @staticmethod
    def chat(content, finish_reason="stop"):
        return {"choices": [{"message": {"content": content}, "finish_reason": finish_reason}]}

    def test_evren_writes_the_analysis_with_thinking_on(self):
        self.evren_answers((200, self.chat(json.dumps(valid_output()))))
        response = self.analyze()

        self.assertEqual(response.status_code, 200)
        stored = self.EventRepository.create.call_args.args[0]["response"]
        self.assertEqual(stored["model"], "gemma-4-31b (thinking)")
        sent = self.post.call_args.kwargs["json"]
        self.assertEqual(sent["model"], "gemma-4-31b")
        self.assertIs(sent["thinking"], True)
        self.assertEqual(sent["response_format"], {"type": "json_object"})

    def test_evren_temporary_failures_are_retried(self):
        self.evren_answers(
            (503, {"error": "busy"}),
            httpx.ConnectError("refused"),
            (200, self.chat(json.dumps(valid_output()))),
        )
        self.assertEqual(self.analyze().status_code, 200)
        self.assertEqual(self.post.call_count, 3)
        self.assertEqual(self.sleep.call_count, 2)

    def test_evren_timed_out_answer_is_not_requested_again(self):
        # The platform may still be writing it; a second request would pay twice.
        self.evren_answers(httpx.ReadTimeout("queue"))
        self.assertEqual(self.analyze().status_code, 502)
        self.assertEqual(self.post.call_count, 1)

    def test_evren_gives_up_after_the_last_retry(self):
        self.evren_answers(*[(429, {"error": "secret quota detail"})] * 3)
        response = self.analyze()
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("secret", response.text)
        self.assertEqual(self.post.call_count, 3)
        self.EventRepository.create.assert_not_called()

    def test_evren_permanent_failures_are_not_retried(self):
        self.evren_answers((401, {"error": "secret key detail"}))
        response = self.analyze()
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("secret", response.text)
        self.assertEqual(self.post.call_count, 1)

    def test_evren_answer_missing_is_an_invalid_analysis(self):
        for body in [{"unexpected": "secret shape"}, self.chat(None, finish_reason="length")]:
            with self.subTest(body):
                self.evren_answers((200, body))
                response = self.analyze()
                self.assertEqual(response.status_code, 502)
                self.assertNotIn("secret", response.text)
        self.EventRepository.create.assert_not_called()

    def test_event_detail(self):
        event_id = "65a000000000000000000001"
        with patch("app.routes.event_lookup.EventRepository") as repository:
            repository.get_by_id.return_value = {"_id": event_id, "event_text": "x"}
            self.assertEqual(self.api.get(f"/api/events/{event_id}").json()["_id"], event_id)
            repository.get_by_id.return_value = None
            self.assertEqual(self.api.get(f"/api/events/{event_id}").status_code, 404)
        self.assertEqual(self.api.get("/api/events/not-an-id").status_code, 404)


    def test_event_search_returns_the_stored_texts(self):
        with patch("app.routes.analysis.search_events", return_value=[{"event_text": "x"}]) as search:
            response = self.api.get("/api/events/search", params={"q": "canal"})
        self.assertEqual(response.json(), {"results": [{"event_text": "x"}]})
        search.assert_called_once_with("canal")

    def test_event_search_finds_a_word_that_is_still_being_typed(self):
        with patch("app.services.elasticsearch_service.es") as es:
            es.search.return_value = {"hits": {"hits": [{"_source": {"event_text": "Missile attack"}}]}}
            self.assertEqual(search_events("mis"), [{"event_text": "Missile attack"}])
        query = es.search.call_args.kwargs["query"]["multi_match"]
        self.assertEqual((query["query"], query["type"], query["operator"]), ("mis", "bool_prefix", "and"))


class DashboardMetricsTest(unittest.TestCase):
    def test_counts_and_average_risk(self):
        metrics = build_dashboard_metrics([
            {"_id": "a", "event_text": "new", "response": valid_output(risk_score=90, crisis_level="Critical")},
            {"_id": "b", "event_text": "old", "response": {"confidence_score": 10, "crisis_level": "High"}},
            {"_id": "c", "event_text": "open", "response": valid_output(risk_score=50, crisis_level="High")},
        ], decided_event_ids={"a"})
        self.assertEqual(metrics, {
            "averageRiskScore": 70,  # the old record without a risk score is left out
            "analyzedEvents": 3,
            "criticalEvents": 1,
            "awaitingDecision": 1,  # "old" has no courses of action, so it cannot be decided
        })

    def test_no_events_means_unknown_risk(self):
        self.assertIsNone(build_dashboard_metrics([], set())["averageRiskScore"])


if __name__ == "__main__":
    unittest.main()
