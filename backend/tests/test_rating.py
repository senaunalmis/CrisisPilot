import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts import rate_plans as rating


def dataset_entry(event_id: str) -> dict:
    return {
        "id": event_id,
        "name": f"Event {event_id}",
        "start_date": "2021-03-23",
        "location": "Suez Canal",
        "chokepoint": "Suez",
        "type": ["maritime"],
        "day0_description": "A ship blocks the canal.",
        "actual_outcome": {
            "duration_days": 6, "observed_delay_days": None, "rerouting": "Cape of Good Hope",
            "freight_rate_change": None, "mitigations_taken": ["Convoys waited"], "secondary_effects": [],
        },
        "sources": ["https://example.com"],
        "curated_by": "test",
        "checked_by": None,
    }


def output(event_id: str, condition: str, repeat: int = 1) -> dict:
    courses = [
        {
            "name": f"Course {number}",
            "description": f"As in EVT-002 (Event EVT-002, 2019), option {number} for 2021. It has been used before.",
            "claims": [],
        }
        for number in (1, 2, 3)
    ]
    return {
        "event_id": event_id,
        "condition": condition,
        "repeat": repeat,
        "analysis": {"courses_of_action": courses, "recommended_course": 2},
    }


class RatingTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.results = Path(folder.name) / "run"
        self.results.mkdir()
        self.dataset = Path(folder.name) / "events.json"
        self.dataset.write_text(json.dumps([dataset_entry("EVT-001"), dataset_entry("EVT-002")]), encoding="utf-8")

        outputs = [
            output(event_id, condition)
            for event_id in ("EVT-001", "EVT-002")
            for condition in rating.CONDITIONS
        ] + [output("EVT-001", "keyword", repeat=2)]
        with (self.results / "outputs.jsonl").open("w", encoding="utf-8") as file:
            file.writelines(json.dumps(item) + "\n" for item in outputs)

    def export(self) -> Path:
        folder, _ = rating.export(self.results, self.dataset, repeat=1, seed=1)
        return folder

    def read(self, path: Path) -> list[dict]:
        with path.open(encoding="utf-8-sig") as file:
            return list(csv.DictReader(file, delimiter=";"))

    def fill(self, rater: str, scores: dict[str, str]) -> None:
        path = self.results / "rating" / f"sheet_rater_{rater}.csv"
        rows = self.read(path)
        for row in rows:
            row["score"] = scores[row["item"]]
        rating._write_csv(path, rating.SHEET_FIELDS, rows)

    def test_sheets_hide_the_condition_and_the_key_finds_it(self):
        folder = self.export()
        sheet = self.read(folder / "sheet_rater_A.csv")
        key = self.read(folder / "key.csv")

        self.assertEqual(len(sheet), 6)  # repeat 1 only
        self.assertEqual(sheet, self.read(folder / "sheet_rater_B.csv"))
        self.assertNotIn("condition", sheet[0])
        courses = [row[f"course_{number}"] for row in sheet for number in (1, 2, 3)]
        self.assertNotIn("EVT-", " ".join(courses))
        self.assertIn("[past event]", sheet[0]["course_1"])
        # Other years are hidden; the year of the event itself stays.
        self.assertNotIn("2019", " ".join(courses))
        self.assertIn("2021", sheet[0]["course_1"])
        self.assertEqual(sheet[0]["what_was_done"], "Convoys waited | Rerouting: Cape of Good Hope")
        self.assertEqual([row["item"] for row in sheet], [row["item"] for row in key])
        self.assertEqual(
            sorted((row["event_id"], row["condition"]) for row in key),
            sorted((event_id, condition) for event_id in ("EVT-001", "EVT-002") for condition in rating.CONDITIONS),
        )
        self.assertTrue((folder / "RUBRIC.txt").exists())

    def test_wording_about_past_events_is_listed_for_a_check(self):
        folder = self.export()
        to_check = self.read(folder / "check_before_sending.csv")
        # Each course has two such sentences: "Course n: As in ..." and "... has been used before."
        self.assertEqual(len(to_check), 6 * 3 * 2)
        self.assertEqual({row["sentence"].split()[0] for row in to_check}, {"Course", "It"})

    def test_the_order_does_not_follow_the_runs(self):
        key = self.read(self.export() / "key.csv")
        in_run_order = [(event_id, condition) for event_id in ("EVT-001", "EVT-002") for condition in rating.CONDITIONS]
        self.assertNotEqual([(row["event_id"], row["condition"]) for row in key], in_run_order)

    def test_existing_sheets_are_never_overwritten(self):
        self.export()
        with self.assertRaises(rating.RatingError):
            self.export()

    def test_unknown_events_are_reported(self):
        self.dataset.write_text(json.dumps([dataset_entry("EVT-001")]), encoding="utf-8")
        with self.assertRaisesRegex(rating.RatingError, "EVT-002"):
            self.export()

    def test_score_gives_means_per_condition_and_agreement(self):
        key = self.read(self.export() / "key.csv")
        first = {row["item"]: "2" if row["condition"] == "semantic" else "1" for row in key}
        second = dict(first)
        second[key[0]["item"]] = "0"
        self.fill("A", first)
        self.fill("B", second)

        summary = {line["condition"]: line for line in rating.score(self.results)}

        self.assertEqual(summary["semantic"]["rater_A_mean"], 2)
        self.assertEqual(summary["all"]["items"], 6)
        self.assertEqual(summary["all"]["exact_agreement"], round(5 / 6, 3))
        self.assertIsNotNone(summary["all"]["cohen_kappa"])
        self.assertTrue((self.results / "rating" / "summary.csv").exists())

    def test_missing_or_wrong_scores_are_reported(self):
        key = self.read(self.export() / "key.csv")
        scores = {row["item"]: "1" for row in key}
        self.fill("B", scores)
        for wrong in ["", "3", "iyi"]:
            with self.subTest(wrong):
                self.fill("A", {**scores, key[0]["item"]: wrong})
                with self.assertRaisesRegex(rating.RatingError, key[0]["item"]):
                    rating.score(self.results)

    def test_added_or_repeated_rows_are_reported(self):
        key = self.read(self.export() / "key.csv")
        self.fill("B", {row["item"]: "1" for row in key})
        path = self.results / "rating" / "sheet_rater_A.csv"
        rows = [{**row, "score": "1"} for row in self.read(path)]
        for extra, message in [(rows[0], "more than once"), ({**rows[0], "item": "R999"}, "R999")]:
            with self.subTest(message):
                rating._write_csv(path, rating.SHEET_FIELDS, rows + [extra])
                with self.assertRaisesRegex(rating.RatingError, message):
                    rating.score(self.results)

    def test_a_sheet_saved_by_turkish_excel_can_be_read(self):
        folder = self.export()
        key = self.read(folder / "key.csv")
        self.fill("A", {row["item"]: "1" for row in key})
        path = folder / "sheet_rater_B.csv"
        rows = self.read(path)
        lines = ["item;score;note"] + [f"{row['item']};2;güçlü öneri" for row in rows]
        path.write_bytes("\r\n".join(lines).encode("cp1254"))

        self.assertEqual(rating.score(self.results)[-1]["rater_B_mean"], 2)


class KappaTest(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(rating.cohen_kappa([0, 1, 2, 2], [0, 1, 2, 2]), 1.0)
        # Observed 0.5, expected 0.5: no agreement beyond chance.
        self.assertEqual(rating.cohen_kappa([0, 0, 1, 1], [0, 1, 0, 1]), 0.0)
        self.assertEqual(rating.cohen_kappa([0, 1, 2, 1, 0, 2], [0, 1, 2, 2, 0, 1]), 0.5)

    def test_undefined_when_both_use_one_score(self):
        self.assertIsNone(rating.cohen_kappa([1, 1, 1], [1, 1, 1]))
