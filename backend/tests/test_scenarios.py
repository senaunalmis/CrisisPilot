"""The database is replaced by a list, so no service is needed."""
import os
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from bson import ObjectId
from fastapi.testclient import TestClient

from app.main import app

EVENT = {"_id": ObjectId(), "title": "Canal blocked"}


class ScenarioTest(unittest.TestCase):
    def setUp(self):
        self.stored = []
        self.shipments = []
        repository = self.replace("app.services.scenario_service.ScenarioRepository")
        repository.add.side_effect = self.add
        repository.latest.side_effect = lambda limit: self.stored[::-1][:limit]
        repository.get_by_id.side_effect = lambda key: next(
            (item for item in self.stored if item["_id"] == key), None
        )
        self.events = self.replace("app.routes.event_lookup.EventRepository")
        self.events.get_by_id.return_value = EVENT
        shipments = self.replace("app.services.impact_service.list_shipments")
        shipments.side_effect = lambda: {"shipments": self.shipments}
        self.api = TestClient(app)

    def replace(self, target):
        patcher = patch(target)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def add(self, scenario):
        key = ObjectId()
        self.stored.append({**scenario, "_id": key})
        return MagicMock(inserted_id=key)

    def save(self, **changes):
        scenario = {"name": "Hormuz closed", "closed_passages": ["ormuz"], "saved_by": "Sena"}
        return self.api.post("/api/scenarios", json={**scenario, **changes})

    def test_a_saved_scenario_is_listed_with_its_key_figures(self):
        response = self.save(name="  Hormuz closed ", note="Worst case")
        self.assertEqual(response.status_code, 201)
        [listed] = self.api.get("/api/scenarios").json()["scenarios"]
        self.assertEqual(listed, response.json())
        self.assertEqual((listed["name"], listed["note"]), ("Hormuz closed", "Worst case"))
        self.assertEqual(listed["closedPassages"], [{"id": "ormuz", "name": "Strait of Hormuz"}])
        self.assertEqual((listed["pairs"], listed["affected"], listed["withoutRoute"]), (1225, 96, 96))
        self.assertIsNone(listed["medianExtraDays"])
        self.assertIsNone(listed["event"])
        self.assertNotIn("impact", listed)

    def test_an_opened_scenario_keeps_the_figures_of_that_moment(self):
        self.shipments = [{
            "id": "1", "name": "Spare parts", "origin": {"name": "A"}, "destination": {"name": "B"},
            "passagesAhead": ["ormuz"],
        }]
        saved = self.save().json()
        self.shipments = []
        opened = self.api.get(f"/api/scenarios/{saved['id']}").json()
        self.assertEqual([shipment["name"] for shipment in opened["impact"]["shipments"]], ["Spare parts"])
        self.assertEqual(opened["impact"]["closedPassages"], ["ormuz"])
        self.assertEqual({key: opened[key] for key in saved}, saved)

    def test_the_event_is_kept(self):
        saved = self.save(event_id=str(EVENT["_id"])).json()
        self.assertEqual(saved["event"], {"id": str(EVENT["_id"]), "title": "Canal blocked"})

    def test_newest_first(self):
        for name in ("First", "Second"):
            self.save(name=name)
        listed = self.api.get("/api/scenarios").json()["scenarios"]
        self.assertEqual([scenario["name"] for scenario in listed], ["Second", "First"])

    def test_invalid_scenarios_are_refused(self):
        for changes, status in [
            ({"name": "  "}, 422),
            ({"saved_by": ""}, 422),
            ({"closed_passages": []}, 422),
            ({"closed_passages": ["kiel"]}, 400),
            ({"event_id": "bad"}, 404),
        ]:
            with self.subTest(changes=changes):
                self.assertEqual(self.save(**changes).status_code, status)
        self.assertEqual(self.stored, [])

    def test_unknown_scenarios(self):
        for key in ("bad", str(ObjectId())):
            with self.subTest(key=key):
                self.assertEqual(self.api.get(f"/api/scenarios/{key}").status_code, 404)


if __name__ == "__main__":
    unittest.main()
