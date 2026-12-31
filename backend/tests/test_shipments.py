"""Uses the real sea network of the searoute package. The database is replaced."""
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from bson import ObjectId

from app.services.route_service import PASSAGES
from app.services.shipment_service import present
from app.services.voyage import locate
from tests.signed_in import signed_in_client

NOW = datetime(2027, 1, 10, 12, tzinfo=timezone.utc)
BAB_EL_MANDEB = {"name": "Bab el-Mandeb", "latitude": 12.6, "longitude": 43.3}
SINGAPORE_ROTTERDAM = {
    "name": "Medical supplies",
    "origin": "SGSIN",
    "destination": "NLRTM",
    "speed_knots": 14,
    "passages": ["Suez Canal", "Bab el-Mandeb", "Strait of Gibraltar", "Strait of Malacca"],
}


def event(location, **changes):
    analysis = {"location": location, "crisis_level": "Critical"}
    return {"_id": ObjectId(), "title": "Attack on a ship", "response": analysis, **changes}


class ShipmentTest(unittest.TestCase):
    def setUp(self):
        for target in (
            "app.services.shipment_service.ShipmentRepository",
            "app.services.shipment_alerts.EventRepository",
            "app.services.shipment_service.utc_now",
        ):
            patcher = patch(target)
            setattr(self, target.rsplit(".", 1)[1], patcher.start())
            self.addCleanup(patcher.stop)
        for module in ("models.shipment", "services.shipment_alerts"):
            clock = patch(f"app.{module}.utc_now", return_value=NOW)
            clock.start()
            self.addCleanup(clock.stop)

        self.utc_now.return_value = NOW
        self.EventRepository.created_since.return_value = []
        self.ShipmentRepository.add.return_value = MagicMock(inserted_id=ObjectId())
        self.ShipmentRepository.replace_route.return_value = True
        self.api = signed_in_client()

    def create(self, days_ago=0, **changes):
        departed_at = (NOW - timedelta(days=days_ago)).isoformat()
        return self.api.post(
            "/api/shipments", json={**SINGAPORE_ROTTERDAM, "departed_at": departed_at, **changes}
        )

    def stored(self, days_ago=0, **changes) -> dict:
        self.assertEqual(self.create(days_ago, **changes).status_code, 201)
        shipment = self.ShipmentRepository.add.call_args.args[0]
        self.ShipmentRepository.get_open_by_id.return_value = shipment
        return shipment

    def post(self, shipment, action, **body):
        return self.api.post(f"/api/shipments/{shipment['_id']}/{action}", json=body)


class TrackingTest(ShipmentTest):
    def test_position_follows_time_and_speed(self):
        shipment = self.stored(days_ago=5)
        progress = locate(shipment, NOW)
        self.assertAlmostEqual(progress["sailed_nm"], 5 * 24 * 14)
        view = present(shipment, [], NOW)
        self.assertEqual(view["status"], "underway")
        self.assertAlmostEqual((view["arrivesAt"] - NOW).days, 19, delta=2)

    def test_starts_and_ends_at_the_ports(self):
        shipment = self.stored(days_ago=-2)
        line = shipment["route"]["coordinates"]
        planned = present(shipment, [], NOW)
        self.assertEqual((planned["status"], planned["position"]), ("planned", line[0]))
        arrived = present(shipment, [], NOW + timedelta(days=60))
        self.assertEqual(arrived["status"], "arrived")
        self.assertEqual(arrived["remainingNm"], 0)
        for value, expected in zip(arrived["position"], line[-1]):
            self.assertAlmostEqual(value, expected)

    def test_passages_ahead_shrink_as_the_ship_sails(self):
        shipment = self.stored()
        ahead = [
            present(shipment, [], shipment["route"]["started_at"] + timedelta(days=days))["passagesAhead"]
            for days in range(60)
        ]
        self.assertEqual({PASSAGES[passage] for passage in ahead[0]}, set(shipment["route"]["passages"]) & set(PASSAGES.values()))
        self.assertTrue(ahead[0])
        self.assertEqual(ahead[-1], [])
        for earlier, later in zip(ahead, ahead[1:]):
            self.assertLessEqual(set(later), set(earlier))

    def test_refuses_unusable_shipments(self):
        self.assertEqual(self.create(passages=["Panama Canal"]).status_code, 409)
        self.assertEqual(self.create(origin="XXXXX").status_code, 400)
        self.assertEqual(self.create(name="   ").status_code, 422)
        self.assertEqual(self.create(speed_knots=0.0001).status_code, 422)
        self.assertEqual(self.create(days_ago=500).status_code, 422)
        self.assertEqual(self.create(departed_at="2027-01-10T12:00:00").status_code, 422)
        self.ShipmentRepository.add.assert_not_called()

    def test_unknown_shipment(self):
        self.ShipmentRepository.get_open_by_id.return_value = None
        for shipment_id in ("bad", ObjectId()):
            self.assertEqual(self.post({"_id": shipment_id}, "close").status_code, 404)


class ImpactTest(ShipmentTest):
    def view(self, shipment, *events, now=NOW):
        return present(shipment, list(events), now)

    def test_arrival_is_compared_with_need_and_stock(self):
        arrives_at = self.view(self.stored())["arrivesAt"]
        shipment = self.stored(
            needed_by=(arrives_at - timedelta(days=3)).isoformat(),
            stock_until=(arrives_at + timedelta(days=2)).isoformat(),
        )
        impact = self.view(shipment)["impact"]
        self.assertEqual(impact["delayDays"], 0)
        self.assertEqual((impact["daysAfterNeed"], impact["daysAfterStock"]), (3, -2))

    def test_shipment_without_needs(self):
        shipment = self.stored()
        # Shipments from before this feature do not have the fields.
        del shipment["needed_by"], shipment["stock_until"]
        view = self.view(shipment)
        self.assertIsNone(view["impact"]["daysAfterNeed"])
        self.assertIsNone(view["impact"]["daysAfterStock"])
        self.assertIsNone(view["closure"])

    def test_closure_shows_the_effect_of_the_way_around(self):
        shipment = self.stored(days_ago=2)
        shipment["needed_by"] = self.view(shipment)["arrivesAt"] + timedelta(days=4)
        view = self.view(shipment, event(BAB_EL_MANDEB))
        closure = view["closure"]
        self.assertEqual(closure["closedPassages"], ["babalmandab"])
        self.assertAlmostEqual(closure["impact"]["delayDays"], 10, delta=2)
        self.assertAlmostEqual(
            closure["impact"]["daysAfterNeed"], closure["impact"]["delayDays"] - 4, delta=0.11
        )
        # The current route is still on time.
        self.assertEqual(view["impact"]["daysAfterNeed"], -4)

    def test_closure_agrees_with_the_options_and_the_new_route(self):
        shipment = self.stored(days_ago=2)
        closure = self.view(shipment, event(BAB_EL_MANDEB))["closure"]
        [option, *_] = self.post(shipment, "reroute-options", closed_passages=["babalmandab"]).json()["options"]
        self.assertEqual(option["impact"]["delayDays"], closure["impact"]["delayDays"])
        changed = self.post(
            shipment, "reroute", closed_passages=["babalmandab"], passages=option["passages"],
            route_version=0, reason="Attack",
        ).json()
        # The delay still refers to the first plan.
        self.assertAlmostEqual(changed["impact"]["delayDays"], option["impact"]["delayDays"], delta=0.11)

    def test_waiting_shipment_counts_from_its_departure(self):
        leaving, waiting = (self.stored(days_ago=-days) for days in (0, 10))
        delays = [
            self.view(shipment, event(BAB_EL_MANDEB))["closure"]["impact"]["delayDays"]
            for shipment in (leaving, waiting)
        ]
        self.assertAlmostEqual(delays[0], delays[1], delta=0.11)

    def test_no_closure_after_a_review_or_the_passage(self):
        attack = event(BAB_EL_MANDEB)
        shipment = self.stored(days_ago=2)
        shipment["reviews"] = [{
            "event_id": str(attack["_id"]), "decided_at": NOW, "decided_by": "Sena", "reason": "Escort",
        }]
        self.assertIsNone(self.view(shipment, attack)["closure"])
        self.assertIsNone(self.view(self.stored(days_ago=17), attack)["closure"])

    def test_closure_without_another_sea_route(self):
        shipment = self.stored(origin="SARTA", destination="SGSIN", passages=["Strait of Hormuz", "Strait of Malacca"])
        hormuz = {"name": "Strait of Hormuz", "latitude": 26.5, "longitude": 56.3}
        closure = self.view(shipment, event(hormuz))["closure"]
        self.assertEqual(closure, {"closedPassages": ["ormuz"], "impact": None})

    def test_needs_can_be_changed_and_removed(self):
        shipment = self.stored()
        arrives_at = self.view(shipment)["arrivesAt"]
        view = self.post(shipment, "needs", needed_by=arrives_at.isoformat()).json()
        self.assertEqual(view["impact"]["daysAfterNeed"], 0)
        self.ShipmentRepository.set_needs.assert_called_with(
            shipment["_id"], {"needed_by": arrives_at}
        )
        self.post(shipment, "needs", needed_by=None)
        self.ShipmentRepository.set_needs.assert_called_with(shipment["_id"], {"needed_by": None})
        for refused in ("2027-01-20T00:00:00", "2040-01-01T00:00:00Z"):
            self.assertEqual(self.post(shipment, "needs", stock_until=refused).status_code, 422)

    def test_need_before_the_departure_is_refused(self):
        early, departure = (NOW - timedelta(days=days) for days in (6, 5))
        self.assertEqual(self.create(days_ago=5, needed_by=early.isoformat()).status_code, 409)
        self.ShipmentRepository.add.assert_not_called()

        shipment = self.stored(days_ago=5)
        # After a change on the way, the departure is still that of the first route.
        change = {
            "decided_at": NOW, "decided_by": "A", "reason": "x", "previous_route": shipment["route"],
        }
        shipment = {**shipment, "route": {**shipment["route"], "started_at": NOW}, "route_changes": [change]}
        self.ShipmentRepository.get_open_by_id.return_value = shipment
        response = self.post(shipment, "needs", needed_by=early.isoformat())
        self.assertEqual(response.status_code, 409)
        self.assertIn("Check the year", response.json()["detail"])
        self.ShipmentRepository.set_needs.assert_not_called()
        self.assertEqual(self.post(shipment, "needs", needed_by=departure.isoformat()).status_code, 200)

    def test_stock_can_be_used_up_before_the_departure(self):
        shipment = self.stored(stock_until=(NOW - timedelta(days=3)).isoformat())
        self.assertGreater(self.view(shipment)["impact"]["daysAfterStock"], 20)

    def test_changing_one_date_keeps_the_other(self):
        shipment = self.stored()
        shipment["needed_by"] = self.view(shipment)["arrivesAt"] + timedelta(days=7)
        view = self.post(shipment, "needs", stock_until=NOW.isoformat()).json()
        self.assertEqual(view["impact"]["daysAfterNeed"], -7)
        self.ShipmentRepository.set_needs.assert_called_once_with(
            shipment["_id"], {"stock_until": NOW}
        )

    def test_request_without_dates_changes_nothing(self):
        self.assertEqual(self.post(self.stored(), "needs").status_code, 200)
        self.ShipmentRepository.set_needs.assert_not_called()


class AlertTest(ShipmentTest):
    def alerts(self, shipment, *events, now=NOW):
        return present(shipment, list(events), now)["alerts"]

    def test_event_ahead_raises_an_alert(self):
        [alert] = self.alerts(self.stored(days_ago=5), event(BAB_EL_MANDEB))
        self.assertEqual(alert["affectedPassages"], ["babalmandab"])
        self.assertLess(alert["distanceKm"], 100)
        self.assertGreater(alert["daysAhead"], 1)
        self.assertIsNone(alert["review"])

    def test_no_alert_for_events_behind_far_away_or_without_location(self):
        shipment = self.stored(days_ago=17)
        far = {"name": "Houston", "latitude": 29.7, "longitude": -95.3}
        self.assertEqual(self.alerts(shipment, event(BAB_EL_MANDEB), event(far), event(None)), [])

    def test_days_ahead_include_the_wait_for_departure(self):
        [sailing] = self.alerts(self.stored(), event(BAB_EL_MANDEB))
        [waiting] = self.alerts(self.stored(days_ago=-10), event(BAB_EL_MANDEB))
        self.assertAlmostEqual(waiting["daysAhead"], sailing["daysAhead"] + 10, places=1)

    def test_no_alert_after_arrival(self):
        rotterdam = {"name": "Rotterdam", "latitude": 51.9, "longitude": 4.1}
        shipment = self.stored()
        self.assertEqual(len(self.alerts(shipment, event(rotterdam))), 1)
        self.assertEqual(self.alerts(shipment, event(rotterdam), now=NOW + timedelta(days=60)), [])

    def test_event_between_distant_route_points(self):
        # Two points of this Pacific route are 700 miles apart.
        shipment = self.stored(origin="JPYOK", destination="USLAX", passages=[])
        line = shipment["route"]["coordinates"]
        a, b = max(zip(line, line[1:]), key=lambda pair: abs(pair[1][0] - pair[0][0]))
        longitude = ((a[0] + b[0]) / 2 + 180) % 360 - 180
        middle = {"name": "Pacific", "latitude": (a[1] + b[1]) / 2, "longitude": longitude}
        self.assertEqual(len(self.alerts(shipment, event(middle))), 1)

    def test_only_recent_events_are_used(self):
        self.ShipmentRepository.get_open.return_value = []
        self.api.get("/api/shipments")
        self.EventRepository.created_since.assert_called_with(NOW - timedelta(days=30))

    def test_review_is_recorded_and_ends_with_the_route(self):
        shipment = self.stored(days_ago=5)
        attack = event(BAB_EL_MANDEB)
        self.EventRepository.created_since.return_value = [attack]
        body = {"event_id": str(attack["_id"]), "reason": "Convoy arranged", "route_version": 0}
        response = self.post(shipment, "reviews", **body)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["alerts"][0]["review"]["decided_by"], "Sena")

        review = self.ShipmentRepository.add_review.call_args.args[1]
        later = {"decided_at": NOW + timedelta(hours=1)}
        changed = {**shipment, "reviews": [review], "route_changes": [
            {
                **later, "decided_by": "Sena", "reason": "x",
                "previous_route": shipment["route"],
            }
        ]}
        [alert] = self.alerts(changed, attack)
        self.assertIsNone(alert["review"])

        self.assertEqual(self.post(shipment, "reviews", **{**body, "event_id": "x"}).status_code, 409)


class RerouteTest(ShipmentTest):
    CLOSED = ["babalmandab", "suez"]

    def test_new_route_starts_at_the_ship(self):
        shipment = self.stored(days_ago=5)
        position = locate(shipment, NOW)["position"]
        [best, *_] = self.post(
            shipment, "reroute-options", closed_passages=self.CLOSED
        ).json()["options"]
        self.assertEqual(best["coordinates"][0], position)
        self.assertIn("Cape of Good Hope", best["passages"])
        self.assertGreater(best["extraDays"], 5)

        response = self.post(
            shipment, "reroute", closed_passages=self.CLOSED, passages=best["passages"],
            reason="Attacks", route_version=0,
        )
        self.assertEqual(response.status_code, 200)
        self.EventRepository.created_since.return_value = []
        view = response.json()
        self.assertEqual(view["position"], position)
        self.assertEqual(view["routeChanges"][0]["reason"], "Attacks")
        change = self.ShipmentRepository.replace_route.call_args.args[2]
        self.assertEqual(change["previous_route"], shipment["route"])
        self.assertEqual(change["decided_by"], "Sena")

    def test_too_large_ship_is_never_sent_through_panama(self):
        line = {"origin": "CNSHA", "destination": "USNYC"}
        via_suez = self.api.post(
            "/api/routes", json={**line, "speed_knots": 14, "too_large_for_panama": True}
        ).json()["usual"]["passages"]
        shipment = self.stored(days_ago=2, **line, passages=via_suez, too_large_for_panama=True)

        def option_passages():
            options = self.post(shipment, "reroute-options", closed_passages=["suez"]).json()["options"]
            self.assertTrue(options)
            return [passage for option in options for passage in option["passages"]]

        def delay():
            return present(shipment, [event(BAB_EL_MANDEB)], NOW)["closure"]["impact"]["delayDays"]

        self.assertTrue(present(shipment, [], NOW)["tooLargeForPanama"])
        self.assertNotIn("Panama Canal", option_passages())
        delay_of_large_ship = delay()

        # Shipments from before this option do not have the field.
        del shipment["too_large_for_panama"]
        self.assertFalse(present(shipment, [], NOW)["tooLargeForPanama"])
        self.assertIn("Panama Canal", option_passages())
        self.assertLess(delay(), delay_of_large_ship)

    def test_open_route_ahead_is_the_current_one(self):
        shipment = self.stored(days_ago=5)
        [best, *_] = self.post(shipment, "reroute-options").json()["options"]
        self.assertAlmostEqual(best["extraNm"], 0, delta=2)

    def test_says_when_the_ship_is_inside_a_closed_passage(self):
        # The network has a single line, 73 miles long, for this strait.
        shipment = self.stored()
        inside = next(
            hours for hours in range(100)
            if 99.9 < locate(shipment, NOW + timedelta(hours=hours))["position"][0] < 100.4
        )
        self.utc_now.return_value = NOW + timedelta(hours=inside)
        for closed, expected in ((["malacca"], "Strait of Malacca"), (["suez"], None), ([], None)):
            answer = self.post(shipment, "reroute-options", closed_passages=closed).json()
            self.assertEqual(answer["insideClosedPassage"], expected)
        self.utc_now.return_value = NOW
        answer = self.post(shipment, "reroute-options", closed_passages=["malacca"]).json()
        self.assertIsNone(answer["insideClosedPassage"])

    def test_decisions_on_an_outdated_route_are_refused(self):
        shipment = self.stored(days_ago=5)
        attack = event(BAB_EL_MANDEB)
        self.EventRepository.created_since.return_value = [attack]
        change = {"decided_at": NOW - timedelta(hours=1), "decided_by": "B", "reason": "x"}
        self.ShipmentRepository.get_open_by_id.return_value = {**shipment, "route_changes": [change]}
        person = {"reason": "x", "route_version": 0}
        review = self.post(shipment, "reviews", event_id=str(attack["_id"]), **person)
        move = self.post(shipment, "reroute", passages=SINGAPORE_ROTTERDAM["passages"], **person)
        self.assertEqual((review.status_code, move.status_code), (409, 409))
        self.ShipmentRepository.add_review.assert_not_called()
        self.ShipmentRepository.replace_route.assert_not_called()

    def test_keeps_a_later_departure(self):
        shipment = self.stored(days_ago=-2)
        [best, *_] = self.post(
            shipment, "reroute-options", closed_passages=self.CLOSED
        ).json()["options"]
        self.post(shipment, "reroute", closed_passages=self.CLOSED, passages=best["passages"],
                  reason="Attacks", route_version=0)
        route = self.ShipmentRepository.replace_route.call_args.args[1]
        self.assertEqual(route["started_at"], NOW + timedelta(days=2))

    def test_reroute_past_the_180th_meridian(self):
        for origin, destination in (("JPYOK", "USLAX"), ("USLAX", "JPYOK")):
            shipment = self.stored(days_ago=9, origin=origin, destination=destination, passages=[])
            [best, *_] = self.post(shipment, "reroute-options").json()["options"]
            line = best["coordinates"]
            self.assertLess(max(abs(a[0] - b[0]) for a, b in zip(line, line[1:])), 180)
            # The line on the map is slightly longer than the great circle.
            self.assertAlmostEqual(best["extraNm"], 0, delta=10)

    def test_refused_when_arrived_or_changed_meanwhile(self):
        shipment = self.stored(days_ago=60)
        self.assertEqual(self.post(shipment, "reroute-options").status_code, 409)
        shipment = self.stored(days_ago=5)
        self.assertEqual(
            self.post(shipment, "reroute-options", closed_passages=["x"]).status_code, 400
        )
        self.ShipmentRepository.replace_route.return_value = False
        response = self.post(
            shipment, "reroute", passages=SINGAPORE_ROTTERDAM["passages"],
            reason="x", route_version=0,
        )
        self.assertEqual(response.status_code, 409)


if __name__ == "__main__":
    unittest.main()
