"""Answers of PortWatch are faked. No service is needed."""
import os
import unittest
from datetime import date
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from app.services.route_service import get_ports
from scripts import case_study
from scripts.case_study import OBSERVED, PORTS, count_usage, load_averages, plan_pair, summarize

START, END = date(2024, 1, 1), date(2024, 1, 10)


def fake_rows(days=10):
    return [
        {"portid": port_id, "n_total": 5, "n_container": 1, "capacity": 9, "days": days}
        for port_id in OBSERVED.values()
    ]


class PlannerTest(unittest.TestCase):
    def test_ports_exist_and_are_not_repeated(self):
        self.assertEqual(len(set(PORTS)), 50)
        self.assertLessEqual(set(PORTS), get_ports().keys())

    def test_first_options_are_counted(self):
        rows = [
            plan_pair("SGSIN", "NLRTM", ("babalmandab",)),
            plan_pair("CNSHA", "NLRTM", ("babalmandab",)),
            plan_pair("CNSHA", "USLAX", ("babalmandab",)),
        ]
        summary = summarize(rows)
        self.assertEqual((summary["pairs"], summary["affected"], summary["no_route"]), (3, 2, 0))
        self.assertEqual((summary["first_via_cape"], summary["first_via_panama"]), (1, 1))
        self.assertEqual(summary["first_via_panama_to_europe"], 1)
        self.assertEqual(summary["cape_among_options"], 2)
        self.assertEqual(count_usage(rows)["suez"], (2, 0))
        self.assertEqual(count_usage(rows)["south_africa"], (0, 1))

    def test_pairs_without_a_route(self):
        summary = summarize([plan_pair("CNSHA", "AEJEA", ("ormuz",))])
        self.assertEqual((summary["affected"], summary["no_route"]), (1, 1))
        self.assertIsNone(summary["median_extra_days"])


class ObservedTest(unittest.TestCase):
    def test_averages_by_passage(self):
        with patch.object(case_study, "_query", return_value=fake_rows()):
            self.assertEqual(load_averages(START, END)["south_africa"]["n_total"], 5)

    def test_missing_days_are_refused(self):
        for rows in (fake_rows(days=9), fake_rows()[1:]):
            with patch.object(case_study, "_query", return_value=rows), self.assertRaises(ValueError):
                load_averages(START, END)


if __name__ == "__main__":
    unittest.main()
