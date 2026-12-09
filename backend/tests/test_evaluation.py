import unittest
from unittest.mock import patch

from app.models.historical_event import HistoricalEvent
from scripts import run_evaluation as evaluation


def event(event_id="EVT-001", observed_delay=None, checked_by=None) -> HistoricalEvent:
    return HistoricalEvent.model_validate({
        "id": event_id,
        "name": "Canal blocked",
        "start_date": "2021-03-23",
        "location": "Suez Canal",
        "chokepoint": "Suez",
        "type": ["maritime"],
        "day0_description": "A ship blocks the canal.",
        "actual_outcome": {
            "duration_days": 6, "observed_delay_days": observed_delay, "rerouting": None,
            "freight_rate_change": None, "mitigations_taken": [], "secondary_effects": [],
        },
        "sources": ["https://example.com"],
        "curated_by": "test",
        "checked_by": checked_by,
    })


def claim(status, *sources):
    return {"statement": "x", "sources": list(sources), "status": status, "invalid_sources": []}


def analysis(delay=None) -> dict:
    return {
        "model": "gemini-3.8-flash",
        "precedents": [{"id": "EVT-002"}],
        "key_facts": [claim("supported", "EVENT"), claim("supported", "EVT-002")],
        "courses_of_action": [
            {"name": "Reroute", "claims": [claim("assumption")]},
            {"name": "Wait", "claims": [claim("invalid", "EVT-009")]},
            {"name": "Airlift", "claims": []},
        ],
        "recommended_course": 2,
        "grounding": {"claims": 4, "supported": 2, "assumption": 1, "invalid": 1, "rate": 0.5},
        "supply_chain_impact": {"delay_days": delay, "cost_increase_percent": None},
    }


class PrecedentTest(unittest.TestCase):
    def test_llm_only_gets_no_past_events(self):
        with patch.object(evaluation, "find_precedents") as find:
            self.assertEqual(evaluation.precedents_for(event(), "llm_only"), [])
        find.assert_not_called()

    def test_tested_event_is_left_out(self):
        found = [event("EVT-001"), event("EVT-002"), event("EVT-003"), event("EVT-004")]
        with patch.object(evaluation, "find_precedents", return_value=found) as find:
            result = evaluation.precedents_for(event("EVT-001"), "keyword")
        self.assertEqual([item.id for item in result], ["EVT-002", "EVT-003", "EVT-004"])
        self.assertEqual(find.call_args.kwargs, {"mode": "keyword", "size": 4})

    def test_at_most_three_when_the_tested_event_is_not_found(self):
        found = [event("EVT-002"), event("EVT-003"), event("EVT-004"), event("EVT-005")]
        with patch.object(evaluation, "find_precedents", return_value=found):
            self.assertEqual(len(evaluation.precedents_for(event("EVT-001"), "semantic")), 3)


class RowTest(unittest.TestCase):
    def test_row_counts_claims_and_citations(self):
        row = evaluation.build_row(event(), "semantic", 1, analysis(), 12.34)
        self.assertEqual(row["grounding_rate"], 0.5)
        self.assertEqual(row["claims_citing_past_events"], 2)
        self.assertEqual(row["recommended_course"], "Wait")
        self.assertEqual(row["precedent_ids"], "EVT-002")
        self.assertEqual(row["seconds"], 12.3)
        self.assertFalse(row["checked"])

    def test_delay_error_only_with_a_sourced_figure(self):
        self.assertIsNone(evaluation.build_row(event(), "keyword", 1, analysis(delay=4), 1)["delay_abs_error"])
        row = evaluation.build_row(event(observed_delay=10), "keyword", 1, analysis(delay=4), 1)
        self.assertEqual(row["delay_abs_error"], 6)


class SummaryTest(unittest.TestCase):
    def test_summary_per_condition_skips_failed_runs(self):
        rows = [
            evaluation.build_row(event(), "semantic", 1, analysis(), 10),
            evaluation.build_row(event(), "semantic", 2, analysis(), 20),
            evaluation.failed_row(event(), "semantic", 3, Exception("busy"), 1),
        ]
        [summary] = evaluation.summarize(rows)
        self.assertEqual(summary["condition"], "semantic")
        self.assertEqual((summary["runs"], summary["failed"]), (3, 1))
        self.assertEqual(summary["mean_grounding_rate"], 0.5)
        self.assertEqual(summary["unsupported_share"], 0.5)
        self.assertEqual(summary["invalid_claims"], 2)
        self.assertEqual(summary["mean_seconds"], 15)
        self.assertIsNone(summary["delay_mae_days"])


class RunTest(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.out_dir = Path(tempfile.mkdtemp()) / "run"

    def test_writes_rows_and_summary(self):
        with patch.object(evaluation, "find_precedents", return_value=[]), \
                patch.object(evaluation, "analyze_with_precedents", return_value=analysis()):
            summary = evaluation.run([event()], ["llm_only", "keyword"], 1, self.out_dir)
        self.assertEqual([line["condition"] for line in summary], ["llm_only", "keyword"])
        runs = (self.out_dir / "runs.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(runs), 3)
        self.assertTrue((self.out_dir / "summary.csv").exists())

    def test_stops_after_failures_in_a_row(self):
        from app.services.gemini_service import AnalysisError
        events = [event(f"EVT-00{number}") for number in range(1, 5)]
        with patch.object(evaluation, "analyze_with_precedents", side_effect=AnalysisError("quota")):
            summary = evaluation.run(events, ["llm_only"], 1, self.out_dir)
        self.assertEqual(summary[0]["runs"], evaluation.MAX_FAILURES_IN_A_ROW)
