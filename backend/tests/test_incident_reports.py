"""The draft must not contain anything that the event does not prove."""
import unittest
from unittest.mock import patch

from bson import ObjectId
from fastapi.testclient import TestClient

from app.main import app

EVENT = {
    "_id": ObjectId(),
    "title": "Ship attacked",
    "event_text": "A ship was attacked near Mokha.",
    "source": "Example News",
    "source_url": "https://example.com/attack",
    "response": {
        "location": {"name": "Mokha", "latitude": 13.3, "longitude": 43.2},
        "executive_summary": "ASSESSMENT",
        "risk_score": 87,
        "courses_of_action": [{"name": "ASSESSMENT"}],
    },
}
REQUIRED = {
    "imo_number", "vessel_name", "mmsi", "time", "latitude", "longitude",
    "description", "assistance", "email",
}


class IncidentReportTest(unittest.TestCase):
    def draft(self, event):
        with patch("app.routes.event_lookup.EventRepository") as repository:
            repository.get_by_id.return_value = event
            return TestClient(app).get(f"/api/events/{EVENT['_id']}/incident-report")

    def fields(self, event=EVENT):
        response = self.draft(event)
        self.assertEqual(response.status_code, 200)
        return {field["key"]: field for field in response.json()["fields"]}

    def test_has_the_fields_of_the_form(self):
        fields = self.fields()
        self.assertEqual(len(fields), 19)
        self.assertEqual({key for key, field in fields.items() if field["required"]}, REQUIRED)

    def test_only_the_description_is_filled_in(self):
        filled = [key for key, field in self.fields().items() if field["value"]]
        self.assertEqual(filled, ["description"])

    def test_description_names_the_source_and_leaves_the_ai_out(self):
        description = self.fields()["description"]["value"]
        self.assertIn(EVENT["event_text"], description)
        self.assertIn("Example News, https://example.com/attack", description)
        self.assertIn("Not observed by the reporting ship", description)
        self.assertNotIn("ASSESSMENT", description)
        self.assertNotIn("87", description)

    def test_position_of_the_event_is_only_a_hint(self):
        latitude = self.fields()["latitude"]
        self.assertEqual(latitude["value"], "")
        self.assertIn("near Mokha (13.3, 43.2), estimated by the AI model", latitude["hint"])

    def test_event_without_source_and_location(self):
        for response in ({"location": None}, None):
            fields = self.fields({"_id": EVENT["_id"], "event_text": "Something happened.", "response": response})
            self.assertIn("source not recorded", fields["description"]["value"])
            self.assertEqual(fields["latitude"]["hint"], "The position of the ship, not of the event.")

    def test_unknown_event(self):
        self.assertEqual(self.draft(None).status_code, 404)


if __name__ == "__main__":
    unittest.main()
