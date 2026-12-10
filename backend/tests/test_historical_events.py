from datetime import date
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from pydantic import ValidationError

from app.models.historical_event import HistoricalEvent
from app.services import historical_event_service as service
from scripts.load_historical_events import DATASET, read_dataset


def entry(**changes) -> dict:
    return {
        "id": "EVT-001",
        "name": "Canal blockage",
        "start_date": "2020-01-01",
        "location": "Test canal",
        "chokepoint": None,
        "type": ["maritime"],
        "day0_description": "A ship blocks the canal.",
        "actual_outcome": {
            "duration_days": 6,
            "observed_delay_days": None,
            "rerouting": None,
            "freight_rate_change": None,
            "mitigations_taken": ["Tugs sent"],
            "secondary_effects": [],
        },
        "sources": ["https://example.com/a"],
        "curated_by": "A",
        "checked_by": None,
    } | changes


class DatasetTest(unittest.TestCase):
    def read(self, entries):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.json"
            path.write_text(json.dumps(entries), encoding="utf-8")
            return read_dataset(path)

    def test_project_dataset_is_valid(self):
        read_dataset(DATASET)

    def test_rejects_bad_entries(self):
        for changes in [{"sources": []}, {"id": "1"}, {"day0_description": ""}, {"nmae": "x"}]:
            with self.subTest(changes), self.assertRaises(ValidationError):
                self.read([entry(**changes)])

    def test_rejects_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "EVT-001"):
            self.read([entry(), entry()])


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.es = MagicMock()
        self.es.search.return_value = {"hits": {"hits": [{"_source": {"event": entry()}}]}}
        patcher = patch.object(service, "es", self.es)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_semantic_search_uses_the_query_embedding(self):
        with patch.object(service, "embed_texts", return_value=[[0.5]]) as embed:
            [event] = service.find_precedents("vessel aground")
        self.assertEqual(event.id, "EVT-001")
        self.assertEqual(embed.call_args.kwargs["task_type"], "RETRIEVAL_QUERY")
        self.assertEqual(self.es.search.call_args.kwargs["knn"]["query_vector"], [0.5])

    def test_search_can_be_limited_to_earlier_events(self):
        earlier = {"range": {"start_date": {"lt": "2021-03-23"}}}
        with patch.object(service, "embed_texts", return_value=[[0.5]]):
            service.find_precedents("canal", before=date(2021, 3, 23))
        self.assertEqual(self.es.search.call_args.kwargs["knn"]["filter"], [earlier])
        service.find_precedents("canal", mode="keyword", before=date(2021, 3, 23))
        self.assertEqual(self.es.search.call_args.kwargs["query"]["bool"]["filter"], [earlier])

    def test_keyword_search_needs_no_embedding(self):
        with patch.object(service, "embed_texts") as embed:
            service.find_precedents("canal", mode="keyword")
        embed.assert_not_called()
        self.assertNotIn("knn", self.es.search.call_args.kwargs)

    def test_failed_embedding_keeps_the_existing_index(self):
        with patch.object(service, "embed_texts", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                service.replace_historical_events([HistoricalEvent.model_validate(entry())])
        self.es.indices.delete.assert_not_called()


class FormatTest(unittest.TestCase):
    def test_contains_known_facts_only(self):
        text = service.format_precedents([HistoricalEvent.model_validate(entry())])
        self.assertIn("[EVT-001]", text)
        self.assertIn("Duration in days: 6", text)
        self.assertNotIn("Rerouting", text)
        self.assertNotIn("None", text)


if __name__ == "__main__":
    unittest.main()
