"""Uses the real sea network of the searoute package. No service is needed."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from bson import ObjectId

from app.services.route_service import _country_name, find_passages_near, get_ports, plan_routes
from tests.signed_in import signed_in_client


def plan(origin, destination, *closed, speed=14):
    return plan_routes(origin, destination, list(closed), speed)


class RoutePlanTest(unittest.TestCase):
    def test_closed_suez_leads_around_africa(self):
        result = plan("SGSIN", "NLRTM", "suez")
        best = result["alternatives"][0]
        self.assertFalse(result["isUsualOpen"])
        self.assertIn("Suez Canal", result["usual"]["passages"])
        self.assertIn("Cape of Good Hope", best["passages"])
        self.assertGreater(best["distanceNm"], result["usual"]["distanceNm"])

    def test_matches_published_voyage_times(self):
        # EIA (1 February 2024), tanker at 14 knots, Persian Gulf to Rotterdam
        # area: 19 days through Suez, nearly 35 days around the Cape.
        result = plan("SARTA", "NLRTM", "suez")
        self.assertAlmostEqual(result["usual"]["days"], 19, delta=1)
        self.assertAlmostEqual(result["alternatives"][0]["days"], 35, delta=2)

    def test_route_starts_and_ends_at_the_ports(self):
        for origin, destination in [("SGSIN", "NLRTM"), ("JPYOK", "USLAX"), ("USLAX", "JPYOK")]:
            line = plan(origin, destination)["usual"]["coordinates"]
            for code, point in [(origin, line[0]), (destination, line[-1])]:
                port = get_ports()[code]
                self.assertAlmostEqual((point[0] - port["x"]) % 360 % 360, 0, places=6)
                self.assertEqual(point[1], port["y"])
            jumps = [abs(a[0] - b[0]) for a, b in zip(line, line[1:])]
            self.assertLess(max(jumps), 180)

    def test_inland_places_are_not_ports(self):
        self.assertNotIn("USDEN", get_ports())
        self.assertIn("TRMER", get_ports())

    def test_alternatives_are_sorted_distinct_and_avoid_closed_passages(self):
        alternatives = plan("CNSHA", "NLRTM", "suez")["alternatives"]
        distances = [route["distanceNm"] for route in alternatives]
        passages = [tuple(route["passages"]) for route in alternatives]
        self.assertGreater(len(alternatives), 1)
        self.assertEqual(distances, sorted(distances))
        self.assertEqual(len(passages), len(set(passages)))
        self.assertFalse(any("Suez Canal" in names for names in passages))

    def test_days_follow_speed(self):
        slow, fast = (plan("SGSIN", "NLRTM", "suez", speed=s) for s in (10, 20))
        self.assertAlmostEqual(slow["usual"]["days"], 2 * fast["usual"]["days"], delta=0.2)
        self.assertEqual(slow["usual"]["extraDays"], 0)
        self.assertGreater(slow["alternatives"][0]["extraDays"], 0)

    def test_port_behind_a_closed_strait_has_no_alternative(self):
        result = plan("QARLF", "NLRTM", "ormuz")
        self.assertFalse(result["isUsualOpen"])
        self.assertEqual(result["alternatives"], [])

    def test_ports_in_front_of_a_closed_passage_stay_reachable(self):
        for origin, destination, closed in [
            ("PABLB", "USLAX", "panama"),
            ("PAONX", "USNYC", "panama"),
            ("EGSOK", "SGSIN", "suez"),
            ("TRIST", "GRPIR", "bosporus"),
            ("TRAMR", "TRIST", "dardanelles"),
        ]:
            with self.subTest(origin=origin, closed=closed):
                self.assertTrue(plan(origin, destination, closed)["isUsualOpen"])

        # The other side is only left the long way around, or not at all.
        around = plan("PABLB", "USNYC", "panama")
        self.assertFalse(around["isUsualOpen"])
        self.assertIn("Cape Horn", around["alternatives"][0]["passages"])
        self.assertEqual(plan("UAODS", "TRIST", "bosporus")["alternatives"], [])
        self.assertEqual(plan("TRIST", "GRPIR", "dardanelles")["alternatives"], [])

    def test_usual_route_stays_open_when_the_closure_is_elsewhere(self):
        result = plan("SGSIN", "NLRTM", "panama")
        self.assertTrue(result["isUsualOpen"])
        self.assertNotIn(result["usual"], result["alternatives"])


    def test_ship_too_large_for_panama_never_goes_through_it(self):
        fits = plan("CNSHA", "USNYC")
        self.assertIn("Panama Canal", fits["usual"]["passages"])

        large = plan_routes("CNSHA", "USNYC", ["suez"], 14, too_large_for_panama=True)
        routes = [large["usual"], *large["alternatives"]]
        self.assertFalse(any("Panama Canal" in route["passages"] for route in routes))
        # The canal is no closure for this ship: its usual route goes another way.
        self.assertIn("Suez Canal", large["usual"]["passages"])
        self.assertFalse(large["isUsualOpen"])
        self.assertTrue(plan_routes("CNSHA", "USNYC", [], 14, True)["isUsualOpen"])

    def test_large_ship_changes_nothing_away_from_panama(self):
        self.assertEqual(
            plan("SGSIN", "NLRTM")["usual"],
            plan_routes("SGSIN", "NLRTM", [], 14, too_large_for_panama=True)["usual"],
        )


class CountryNameTest(unittest.TestCase):
    def test_country_names_are_readable(self):
        self.assertEqual(_country_name("United_arab_emirates"), "United Arab Emirates")
        self.assertEqual(_country_name("Isle_of_man"), "Isle of Man")


class AffectedPassagesTest(unittest.TestCase):
    def test_finds_the_passage_of_an_event(self):
        hormuz = {"latitude": 26.57, "longitude": 56.25}
        self.assertEqual(find_passages_near(hormuz), ["ormuz"])
        # In front of the Suez Canal, in the Red Sea
        self.assertEqual(find_passages_near({"latitude": 27, "longitude": 34}), ["suez"])
        self.assertEqual(find_passages_near({"latitude": 73, "longitude": 165}), [])
        self.assertEqual(find_passages_near(None), [])


class RouteEndpointTest(unittest.TestCase):
    def setUp(self):
        self.api = signed_in_client()

    def post(self, **changes):
        body = {"origin": "SGSIN", "destination": "NLRTM", "speed_knots": 14}
        return self.api.post("/api/routes", json=body | changes).status_code

    def test_rejects_unusable_requests(self):
        self.assertEqual(self.post(), 200)
        self.assertEqual(self.post(origin="XXXXX"), 400)
        self.assertEqual(self.post(origin="NLRTM"), 400)
        self.assertEqual(self.post(closed_passages=["south_africa"]), 400)
        self.assertEqual(self.post(speed_knots=0), 422)

    def test_routes_near_the_event_say_how_close_they_pass(self):
        # An attack in the Gulf of Suez, in front of the canal
        event = {
            "_id": ObjectId(),
            "title": "Attack",
            "response": {"location": {"name": "Gulf of Suez", "latitude": 28.4, "longitude": 33.2}},
        }
        body = {"origin": "SGSIN", "speed_knots": 14, "closed_passages": ["suez"]}
        url = f"/api/routes?event_id={event['_id']}"

        with patch("app.routes.event_lookup.EventRepository") as repository:
            repository.get_by_id.return_value = event
            near = self.api.post(url, json=body | {"destination": "EGSOK"}).json()
            around = self.api.post(url, json=body | {"destination": "NLRTM"}).json()
            repository.get_by_id.return_value = None
            self.assertEqual(self.api.post(url, json=body | {"destination": "EGSOK"}).status_code, 404)

        self.assertTrue(near["isUsualOpen"])
        self.assertLess(near["usual"]["eventDistanceKm"], 50)
        self.assertLess(around["usual"]["eventDistanceKm"], 50)
        self.assertIsNone(around["alternatives"][0]["eventDistanceKm"])
        without_event = self.api.post("/api/routes", json=body | {"destination": "EGSOK"}).json()
        self.assertNotIn("eventDistanceKm", without_event["usual"])

    def test_affected_passages_of_an_event(self):
        url = "/api/routes/affected-passages/"
        location = {"name": "Suez", "latitude": 30.5, "longitude": 32.3}
        with patch("app.routes.event_lookup.EventRepository") as repository:
            repository.get_by_id.return_value = {"response": {"location": location}}
            response = self.api.get(url + "65a000000000000000000001")
            self.assertEqual(response.json(), {"passages": ["suez"]})
            repository.get_by_id.return_value = None
            self.assertEqual(self.api.get(url + "65a000000000000000000001").status_code, 404)
        self.assertEqual(self.api.get(url + "not-an-id").status_code, 404)


if __name__ == "__main__":
    unittest.main()
