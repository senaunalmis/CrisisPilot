"""Uses the real sea network. The shipments are replaced, so no service is needed."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi.testclient import TestClient

from app.main import app
from app.services.container_network import find_all_routes
from app.services.route_service import CAPES, PASSAGES, find_route, get_ports

NAMES = PASSAGES.keys() | CAPES.keys()


def shipment(name, *passages_ahead):
    return {
        "id": name, "name": name, "origin": {"name": "A"}, "destination": {"name": "B"},
        "passagesAhead": list(passages_ahead),
    }


class ImpactTest(unittest.TestCase):
    def setUp(self):
        patcher = patch("app.services.impact_service.list_shipments", return_value={
            "shipments": [shipment("Through", "suez", "babalmandab"), shipment("Elsewhere", "panama")]
        })
        patcher.start()
        self.addCleanup(patcher.stop)
        self.api = TestClient(app)

    def assess(self, *closed):
        response = self.api.get("/api/impact", params={"closed": closed})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_the_figures_of_the_case_study_are_repeated(self):
        impact = self.assess("babalmandab")
        self.assertEqual((impact["pairs"], impact["affected"], impact["withoutRoute"]), (1225, 319, 0))
        use = {passage["id"]: (passage["before"], passage["after"]) for passage in impact["passages"]}
        self.assertEqual(use["babalmandab"], (319, 0))
        # 227 affected pairs go around the Cape first, on top of the 33 that always do.
        self.assertEqual(use["south_africa"], (33, 260))
        self.assertAlmostEqual(impact["medianExtraDays"], 10.4, delta=0.2)

    def test_ports_that_are_cut_off(self):
        impact = self.assess("ormuz")
        self.assertEqual((impact["affected"], impact["withoutRoute"]), (96, 96))
        self.assertIsNone(impact["medianExtraDays"])
        self.assertIsNone(impact["maxExtraDays"])
        self.assertEqual({port["code"] for port in impact["ports"][:2]}, {"AEJEA", "AEAUH"})
        self.assertEqual(impact["ports"][0]["withoutRoute"], 48)

    def test_shipments_that_still_pass_a_closed_passage(self):
        impact = self.assess("suez")
        self.assertEqual(impact["shipmentCount"], 2)
        [affected] = impact["shipments"]
        self.assertEqual((affected["name"], affected["closedPassagesAhead"]), ("Through", ["Suez Canal"]))

    def test_unknown_or_missing_passages_are_refused(self):
        self.assertEqual(self.api.get("/api/impact", params={"closed": "kiel"}).status_code, 400)
        self.assertEqual(self.api.get("/api/impact").status_code, 422)

    def test_routes_match_the_route_planner(self):
        ports = get_ports()
        for closed in (frozenset(), frozenset({"suez", "panama"})):
            routes = find_all_routes(closed)
            for origin, destination in list(routes)[::60]:
                with self.subTest(origin=origin, destination=destination, closed=closed):
                    start, end = ((ports[code]["x"], ports[code]["y"]) for code in (origin, destination))
                    planned, quick = find_route(start, end, closed), routes[origin, destination]
                    self.assertAlmostEqual(planned["distance_nm"], quick["distance_nm"], delta=1)
                    self.assertEqual(planned["passages"] & NAMES, quick["passages"] & NAMES)

    def test_a_passage_that_no_pair_uses(self):
        impact = self.assess("bosporus")
        self.assertEqual((impact["affected"], impact["ports"]), (0, []))
        [bosporus] = [passage for passage in impact["passages"] if passage["id"] == "bosporus"]
        self.assertEqual(bosporus["before"], 0)


if __name__ == "__main__":
    unittest.main()
