"""The AI model and the database are replaced. The sea network is real."""
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from bson import ObjectId
from fastapi.testclient import TestClient

from app.main import app
from app.models.assistant import AssistantQuery, ChosenPort, Understanding
from app.services import evren_client
from app.services.assistant_service import build_prompt
from app.services.gemini_service import AnalysisError
from app.services.port_search import find_port

MERSIN = {"name": "Mersin", "country": "Turkey"}
SINGAPORE = {"name": "Singapore", "country": None}


def understood(**changes) -> dict:
    return {
        "intent": "route", "origin": MERSIN, "destination": SINGAPORE,
        "closed_passages": [], "other_closures": [], "speed": None, "place": None,
    } | changes


def previous_query(**changes) -> AssistantQuery:
    values = understood() | {"speed_knots": None} | changes
    del values["speed"]
    return AssistantQuery(**values)


class PortSearchTest(unittest.TestCase):
    def find(self, name, country=None, code=None):
        port, choices = find_port(ChosenPort(name=name, country=country, code=code))
        return port and port["code"], [choice["code"] for choice in choices]

    def test_one_match_is_used(self):
        self.assertEqual(self.find("İzmir"), ("TRIZM", []))
        self.assertEqual(self.find("Tripoli", "Lebanon"), ("LBKYE", []))

    def test_several_or_inexact_matches_are_left_to_the_person(self):
        self.assertEqual(self.find("Tripoli"), (None, ["LBKYE", "LYTIP"]))
        self.assertEqual(self.find("Odesa", "Ukraine"), (None, ["UAODS"]))
        self.assertEqual(self.find("Mersin", "Germany"), (None, ["TRMER"]))
        self.assertEqual(self.find("Qqqq"), (None, []))

    def test_the_chosen_port_wins(self):
        self.assertEqual(self.find("Tripoli", "Libya", "LYTIP"), ("LYTIP", []))
        self.assertEqual(self.find("Tripoli", None, "XXXXX")[0], None)


class AssistantTest(unittest.TestCase):
    def setUp(self):
        for target in (
            "app.services.assistant_service.generate_validated",
            "app.services.assistant_service.EventRepository",
            "app.services.assistant_service.list_shipments",
        ):
            patcher = patch(target)
            setattr(self, target.rsplit(".", 1)[1], patcher.start())
            self.addCleanup(patcher.stop)
        self.EventRepository.created_since.return_value = []
        self.api = TestClient(app)

    def ask(self, message="question", previous=None, **changes):
        self.generate_validated.return_value = Understanding(**understood(**changes))
        response = self.api.post(
            "/api/assistant/messages", json={"message": message, "previous": previous}
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_route_figures_come_from_the_route_service(self):
        answer = self.ask(closed_passages=["suez"], speed={"value": 18, "unit": "knots"})["answer"]
        planned = self.api.post("/api/routes", json={
            "origin": "TRMER", "destination": "SGSIN",
            "closed_passages": ["suez"], "speed_knots": 18,
        }).json()
        self.assertFalse(answer["isUsualOpen"])
        for got, expected in zip(answer["alternatives"], planned["alternatives"], strict=True):
            self.assertEqual(got["distanceNm"], expected["distanceNm"])
            self.assertEqual(got["days"], expected["days"])
            self.assertNotIn("coordinates", got)

    def test_assumed_speed_and_events_near_the_route_are_reported(self):
        location = {"name": "Bab el-Mandeb", "latitude": 12.6, "longitude": 43.3}
        self.EventRepository.created_since.return_value = [
            {"_id": ObjectId(), "title": "Attack", "response": {"location": location}}
        ]
        answer = self.ask()["answer"]
        self.assertTrue(answer["isSpeedAssumed"])
        self.assertEqual([item["title"] for item in answer["usual"]["events"]], ["Attack"])
        around_africa = [
            route for route in answer["alternatives"] if "Bab el-Mandeb" not in route["passages"]
        ]
        self.assertTrue(around_africa)
        self.assertEqual(around_africa[0]["events"], [])

    def test_asks_for_missing_and_unclear_ports(self):
        self.assertEqual(
            self.ask(origin={"name": None, "country": "Germany"})["answer"],
            {
                "type": "missingPorts", "missing": ["origin"],
                "closedPassages": [], "otherClosures": [],
            },
        )
        reply = self.ask(origin={"name": "Tripoli", "country": None})
        self.assertEqual(reply["answer"]["type"], "choosePort")
        self.assertEqual(reply["answer"]["field"], "origin")

        chosen = {"name": "Tripoli", "country": "Libya", "code": "LYTIP"}
        self.generate_validated.reset_mock()
        response = self.api.post("/api/assistant/queries", json={**reply["query"], "origin": chosen})
        self.assertEqual(response.json()["answer"]["origin"]["code"], "LYTIP")
        self.generate_validated.assert_not_called()

        # A later message about the same port keeps the choice.
        previous = response.json()["query"]
        later = self.ask(previous=previous, origin={"name": "Tripoli", "country": None})
        self.assertEqual(later["answer"]["origin"]["code"], "LYTIP")
        other = self.ask(previous=previous, origin={"name": "Tripoli", "country": "Lebanon"})
        self.assertEqual(other["answer"]["origin"]["code"], "LBKYE")

    def test_a_closure_without_ports_is_repeated_and_the_ports_are_asked(self):
        answer = self.ask(
            origin=None, destination=None, closed_passages=["suez"], other_closures=["Black Sea"]
        )["answer"]
        self.assertEqual(answer["missing"], ["origin", "destination"])
        self.assertEqual(answer["closedPassages"], [{"id": "suez", "name": "Suez Canal"}])
        self.assertEqual(answer["otherClosures"], ["Black Sea"])

    def test_impossible_values_are_explained(self):
        for changes in (
            {"speed": {"value": 500, "unit": "knots"}},
            {"speed": {"value": 0, "unit": "km/h"}},
            {"destination": MERSIN},
        ):
            with self.subTest(changes=changes):
                self.assertEqual(self.ask(**changes)["answer"]["type"], "problem")

    def test_shipments_and_events_stay_out_of_the_prompt(self):
        self.list_shipments.return_value = {"shipments": [{
            "id": "1", "name": "Secret cargo", "origin": {"name": "A"}, "destination": {"name": "B"},
            "status": "underway", "arrivesAt": datetime.now(timezone.utc),
            "passagesAhead": ["suez", "malacca"],
            "alerts": [{"title": "New", "review": None}, {"title": "Seen", "review": {}}],
        }]}
        [shipment] = self.ask(intent="shipments")["answer"]["shipments"]
        self.assertEqual(shipment["openAlerts"], ["New"])
        self.assertNotIn("Secret cargo", self.generate_validated.call_args.args[0])

        answer = self.ask(
            intent="shipments", closed_passages=["suez", "panama"], other_closures=["Black Sea"]
        )["answer"]
        self.assertEqual(answer["shipments"][0]["closedPassagesAhead"], ["Suez Canal"])
        self.assertEqual(answer["otherClosures"], ["Black Sea"])

    def test_a_speed_in_another_unit_is_converted(self):
        for value, unit, knots in ((30, "km/h", 16), (20, "mph", 17.5), (8, "m/s", 15.5), (18.3, "knots", 18.3)):
            with self.subTest(unit=unit):
                answer = self.ask(speed={"value": value, "unit": unit})["answer"]
                self.assertEqual(answer["speedKnots"], knots)

    def test_what_was_left_out_is_reported(self):
        self.assertEqual(
            self.ask(other_closures=["Kiel Canal"])["answer"]["otherClosures"], ["Kiel Canal"]
        )
        self.assertEqual(self.ask(intent="events", place="Red Sea")["answer"]["place"], "Red Sea")

    def test_events_with_the_highest_risk_come_first(self):
        self.EventRepository.created_since.return_value = [
            {"_id": ObjectId(), "title": str(risk), "response": {"risk_score": risk, "location": None}}
            for risk in (10, None, 90, 50, 60, 70, 80)
        ]
        answer = self.ask(intent="events")["answer"]
        self.assertEqual([item["title"] for item in answer["events"]], ["90", "80", "70", "60", "50"])
        self.assertEqual(answer["total"], 7)

    def test_failures_and_empty_messages(self):
        self.generate_validated.side_effect = AnalysisError("busy")
        response = self.api.post("/api/assistant/messages", json={"message": "x"})
        self.assertEqual(response.status_code, 502)
        for message in ("  ", "x" * 1001):
            response = self.api.post("/api/assistant/messages", json={"message": message})
            self.assertEqual(response.status_code, 422)

    def test_prompt_holds_the_previous_query(self):
        previous = previous_query()
        self.assertIn('"Mersin"', build_prompt("and with Suez closed?", previous))
        self.assertIn("Previous query: none", build_prompt("x", None))


class ThinkingTest(unittest.TestCase):
    def test_analyses_keep_the_configured_setting(self):
        with patch.object(evren_client, "_post") as post, \
                patch.object(evren_client.settings, "evren_thinking", True):
            post.return_value.json.return_value = {"choices": [{"message": {"content": "{}"}}]}
            for given, sent in ((None, True), (False, False)):
                evren_client.complete_json("x", given)
                self.assertEqual(post.call_args.args[0]["thinking"], sent)


if __name__ == "__main__":
    unittest.main()
