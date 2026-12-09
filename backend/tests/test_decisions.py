import unittest
from unittest.mock import MagicMock, patch

from bson import ObjectId
from fastapi.testclient import TestClient

from app.main import app

EVENT_ID = ObjectId()
EVENT = {
    "_id": EVENT_ID,
    "title": "Canal blocked",
    "event_text": "A ship blocks the canal.",
    "response": {
        "courses_of_action": [{"name": "Reroute"}, {"name": "Wait"}, {"name": "Airlift"}],
        "recommended_course": 1,
        "model": "gemini-3.8-flash",
        "grounding": {"rate": 0.75},
    },
}


class DecisionEndpointTest(unittest.TestCase):
    def setUp(self):
        for target in ["app.routes.event_lookup.EventRepository", "app.services.decision_service.DecisionRepository"]:
            patcher = patch(target)
            setattr(self, target.rsplit(".", 1)[1], patcher.start())
            self.addCleanup(patcher.stop)
        self.EventRepository.get_by_id.return_value = EVENT
        self.DecisionRepository.add.return_value = MagicMock(inserted_id=ObjectId())
        self.api = TestClient(app)

    def decide(self, **body):
        decision = {"course": 2, "reason": "Salvage is close.", "decided_by": "Sena", **body}
        return self.api.post(f"/api/events/{EVENT_ID}/decisions", json=decision)

    def test_records_what_the_person_saw(self):
        response = self.decide()
        self.assertEqual(response.status_code, 201)
        stored = self.DecisionRepository.add.call_args.args[0]
        self.assertEqual(stored["event_id"], str(EVENT_ID))
        self.assertEqual(stored["course_name"], "Wait")
        self.assertFalse(stored["followed_recommendation"])
        self.assertEqual(stored["analysis_model"], "gemini-3.8-flash")
        self.assertEqual(stored["grounding_rate"], 0.75)
        self.assertIsNotNone(stored["decided_at"].tzinfo)

    def test_choosing_the_recommendation(self):
        self.decide(course=1)
        self.assertTrue(self.DecisionRepository.add.call_args.args[0]["followed_recommendation"])

    def test_other_action_instead_of_a_course(self):
        response = self.decide(course=None, other_action="Use rail to the next port.")
        self.assertEqual(response.status_code, 201)
        stored = self.DecisionRepository.add.call_args.args[0]
        self.assertIsNone(stored["course_name"])
        self.assertFalse(stored["followed_recommendation"])

    def test_invalid_decisions_are_refused(self):
        for body in [
            {"course": None},
            {"course": 1, "other_action": "Both"},
            {"reason": ""},
            {"decided_by": ""},
            {"course": 4},
        ]:
            with self.subTest(body=body):
                self.assertEqual(self.decide(**body).status_code, 422)
        self.DecisionRepository.add.assert_not_called()

    def test_course_missing_from_an_old_analysis(self):
        self.EventRepository.get_by_id.return_value = {**EVENT, "response": {}}
        self.assertEqual(self.decide().status_code, 400)

    def test_lists_decisions_with_the_stored_id(self):
        with patch("app.routes.decisions.DecisionRepository") as repository:
            repository.for_event.return_value = []
            response = self.api.get(f"/api/events/{str(EVENT_ID).upper()}/decisions")
        self.assertEqual(response.status_code, 200)
        repository.for_event.assert_called_once_with(str(EVENT_ID))

    def test_unknown_event(self):
        self.EventRepository.get_by_id.return_value = None
        self.assertEqual(self.decide().status_code, 404)
        self.assertEqual(self.api.post("/api/events/bad/decisions", json={}).status_code, 422)
