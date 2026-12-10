"""Blind rating of the proposed courses of action by two people.

The evaluation stores every analysis in eval_results/<time>/outputs.jsonl.
This script turns them into a rating sheet and, once two raters have filled
in their copies, computes their agreement and the mean score per condition.

Run from the backend directory:

    python -m scripts.rate_plans export eval_results/<time> --file eval_results/drafts.json
    python -m scripts.rate_plans score eval_results/<time>

export writes to eval_results/<time>/rating/:

    sheet_rater_A.csv, sheet_rater_B.csv
        the same items in a random order, without the condition, so that a
        rater cannot tell which analysis had past events
    key.csv     which item is which analysis; raters must not open it
    RUBRIC.txt  how to score
    check_before_sending.csv
        sentences that may still show that an analysis used past events,
        for the researcher to read and edit in both sheets before sending

score reads the two sheets back, as Excel saved them, and writes summary.csv.
"""
import argparse
import csv
import json
import random
import re
from pathlib import Path
from statistics import mean

from scripts.load_historical_events import DATASET, read_dataset
from scripts.run_evaluation import CONDITIONS

SCORES = (0, 1, 2)
RATERS = ("A", "B")
# Turkish Excel expects semicolons, and reads UTF-8 only with a byte order mark.
DELIMITER = ";"
SHEET_FIELDS = [
    "item", "event", "first_day_report", "what_was_done",
    "course_1", "course_2", "course_3", "recommended", "score", "note",
]
KEY_FIELDS = ["item", "event_id", "condition", "repeat"]
# Identifiers of past events would show which analyses had retrieval.
PAST_EVENT_ID = re.compile(r"EVT-\d{3}")
YEAR = re.compile(r"\b(19|20)\d{2}\b")
# Wording that refers to earlier events. Names and years are hidden
# automatically; sentences like these are left for a person to check.
PAST_EVENT_CUE = re.compile(
    r"\b(previous(ly)?|historical(ly)?|precedents?|in the past|past (events?|crises|crisis|incidents?)"
    r"|similar (events?|crises|crisis|incidents?)|as (in|during|seen in)|like the|has been used|were used)\b"
    r"|\bOperation [A-Z]",
    re.IGNORECASE,
)
CHECK_FIELDS = ["item", "column", "sentence"]

RUBRIC = """Score each item 0, 1 or 2 in the "score" column. Write a short reason in "note".

Read the first-day report and what was actually done. Then compare with the
three proposed courses of action and the recommended one.

  2  The recommended course of action matches the main action actually taken.
  1  The recommended course only partly matches it, or another of the three
     proposed courses matches it.
  0  None of the three courses matches what was done, or the proposal is not
     feasible.

Judge feasibility and match only. Do not reward length or style.
Rate alone: do not discuss items with the other rater until both sheets are
finished. Do not open key.csv.
Save the file as CSV when you are done, keeping its name.
"""


class RatingError(Exception):
    """A sheet is missing, incomplete or does not match the key."""


def _hide_past_events(text: str, event_names: list[str], own_year: int) -> str:
    """Identifiers, names and years of other events, which would show that the
    analysis had past events. The year of the event itself stays."""
    text = PAST_EVENT_ID.sub("[past event]", text)
    for name in event_names:
        text = re.sub(re.escape(name), "[past event]", text, flags=re.IGNORECASE)
    return YEAR.sub(lambda match: match.group() if int(match.group()) == own_year else "[year]", text)


def _course_text(course: dict, event_names: list[str], own_year: int) -> str:
    return _hide_past_events(f"{course['name']}: {course['description']}", event_names, own_year)


def sentences_to_check(sheet: list[dict]) -> list[dict]:
    """Sentences of the course texts that may still refer to past events."""
    found = []
    for row in sheet:
        for column in ("course_1", "course_2", "course_3"):
            for sentence in re.split(r"(?<=[.!?])\s+", row.get(column, "")):
                if PAST_EVENT_CUE.search(sentence):
                    found.append({"item": row["item"], "column": column, "sentence": sentence})
    return found


def _what_was_done(event) -> str:
    outcome = event.actual_outcome
    parts = list(outcome.mitigations_taken)
    if outcome.rerouting:
        parts.append(f"Rerouting: {outcome.rerouting}")
    return " | ".join(parts) or "Not reported"


def read_outputs(results_dir: Path, repeat: int) -> list[dict]:
    path = results_dir / "outputs.jsonl"
    if not path.exists():
        raise RatingError(f"{path} not found. Run the evaluation first.")
    with path.open(encoding="utf-8") as file:
        outputs = [json.loads(line) for line in file if line.strip()]
    return [item for item in outputs if item["repeat"] == repeat]


def build_items(outputs: list[dict], events: dict, seed: int) -> tuple[list[dict], list[dict]]:
    """The sheet rows and the key, in the same shuffled order."""
    shuffled = list(outputs)
    random.Random(seed).shuffle(shuffled)
    # Longest first, so that a name inside a longer name is not cut apart.
    names = sorted((event.name for event in events.values()), key=len, reverse=True)

    sheet, key = [], []
    for number, output in enumerate(shuffled, start=1):
        item = f"R{number:03d}"
        event = events[output["event_id"]]
        analysis = output["analysis"]
        courses = analysis["courses_of_action"]
        sheet.append({
            "item": item,
            "event": event.name,
            "first_day_report": event.day0_description,
            "what_was_done": _what_was_done(event),
            **{
                f"course_{index}": _course_text(course, names, event.start_date.year)
                for index, course in enumerate(courses, start=1)
            },
            "recommended": analysis["recommended_course"],
            "score": "",
            "note": "",
        })
        key.append({
            "item": item,
            "event_id": output["event_id"],
            "condition": output["condition"],
            "repeat": output["repeat"],
        })
    return sheet, key


def _write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields, delimiter=DELIMITER)
        writer.writeheader()
        writer.writerows(rows)


def export(results_dir: Path, dataset: Path, repeat: int, seed: int) -> tuple[Path, int]:
    """The rating folder, and the number of sentences to check before sending."""
    events = {event.id: event for event in read_dataset(dataset)}
    outputs = read_outputs(results_dir, repeat)
    if not outputs:
        raise RatingError(f"No analyses of repeat {repeat} in {results_dir}.")
    missing = {output["event_id"] for output in outputs} - set(events)
    if missing:
        raise RatingError(f"Events not in the dataset: {', '.join(sorted(missing))}. Check --file.")

    rating_dir = results_dir / "rating"
    if rating_dir.exists():
        # Raters may already have scored these sheets.
        raise RatingError(f"{rating_dir} already exists. Move it away to export again.")
    rating_dir.mkdir()

    sheet, key = build_items(outputs, events, seed)
    for rater in RATERS:
        _write_csv(rating_dir / f"sheet_rater_{rater}.csv", SHEET_FIELDS, sheet)
    _write_csv(rating_dir / "key.csv", KEY_FIELDS, key)
    (rating_dir / "RUBRIC.txt").write_text(RUBRIC, encoding="utf-8")
    to_check = sentences_to_check(sheet)
    _write_csv(rating_dir / "check_before_sending.csv", CHECK_FIELDS, to_check)
    return rating_dir, len(to_check)


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        raise RatingError(f"{path} not found.")
    # Excel saves either as UTF-8 or in the Windows Turkish code page.
    for encoding in ("utf-8-sig", "cp1254"):
        try:
            text = path.read_text(encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise RatingError(f"{path.name}: save it as CSV UTF-8 from Excel.")
    delimiter = DELIMITER if text.split("\n", 1)[0].count(DELIMITER) else ","
    return list(csv.DictReader(text.splitlines(), delimiter=delimiter))


def read_scores(path: Path, items: list[str]) -> dict[str, int]:
    """Item to score. Every item of the key must appear once, with a score of 0, 1 or 2."""
    scores = {}
    for row in _read_csv(path):
        item = row.get("item")
        if item not in items:
            raise RatingError(f"{path.name}: item '{item}' is not in the key. Was a row added or changed?")
        if item in scores:
            raise RatingError(f"{path.name}: item {item} appears more than once.")
        value = (row.get("score") or "").strip()
        if value not in {str(score) for score in SCORES}:
            raise RatingError(f"{path.name}, item {row.get('item')}: score must be 0, 1 or 2, not '{value}'.")
        scores[row["item"]] = int(value)

    missing = set(items) - set(scores)
    if missing:
        raise RatingError(f"{path.name}: no score for {', '.join(sorted(missing))}.")
    return {item: scores[item] for item in items}


def cohen_kappa(first: list[int], second: list[int]) -> float | None:
    """Agreement beyond chance. None when it is undefined (one rater used one score only, the same as the other)."""
    count = len(first)
    observed = sum(a == b for a, b in zip(first, second)) / count
    expected = sum((first.count(score) / count) * (second.count(score) / count) for score in SCORES)
    if expected == 1:
        return None
    return round((observed - expected) / (1 - expected), 3)


def score(results_dir: Path) -> list[dict]:
    rating_dir = results_dir / "rating"
    key = _read_csv(rating_dir / "key.csv")
    items = [row["item"] for row in key]
    first, second = (read_scores(rating_dir / f"sheet_rater_{rater}.csv", items) for rater in RATERS)

    summary = []
    for condition in CONDITIONS:
        condition_items = [row["item"] for row in key if row["condition"] == condition]
        if not condition_items:
            continue
        summary.append({
            "condition": condition,
            "items": len(condition_items),
            # Each item counts once: the mean of the two raters' scores.
            "mean_score": round(mean((first[item] + second[item]) / 2 for item in condition_items), 3),
            "rater_A_mean": round(mean(first[item] for item in condition_items), 3),
            "rater_B_mean": round(mean(second[item] for item in condition_items), 3),
        })
    summary.append({
        "condition": "all",
        "items": len(items),
        "mean_score": round(mean((first[item] + second[item]) / 2 for item in items), 3),
        "rater_A_mean": round(mean(first.values()), 3),
        "rater_B_mean": round(mean(second.values()), 3),
        "exact_agreement": round(sum(first[item] == second[item] for item in items) / len(items), 3),
        "cohen_kappa": cohen_kappa([first[item] for item in items], [second[item] for item in items]),
    })

    fields = list(summary[-1])
    with (rating_dir / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Blind rating of the proposed courses of action.")
    commands = parser.add_subparsers(dest="command", required=True)

    export_command = commands.add_parser("export", help="write the rating sheets")
    export_command.add_argument("results", type=Path, help="an eval_results/<time> folder")
    export_command.add_argument("--file", type=Path, default=DATASET, help="the dataset the evaluation used")
    export_command.add_argument("--repeat", type=int, default=1, help="which repeat to rate (default: 1)")
    export_command.add_argument("--seed", type=int, default=2027, help="for the item order")

    score_command = commands.add_parser("score", help="compare the two filled sheets")
    score_command.add_argument("results", type=Path, help="an eval_results/<time> folder")

    arguments = parser.parse_args()
    try:
        if arguments.command == "export":
            folder, to_check = export(arguments.results, arguments.file, arguments.repeat, arguments.seed)
            print(f"Rating sheets: {folder}.")
            if to_check:
                print(
                    f"{to_check} sentences may still show that past events were used: see "
                    "check_before_sending.csv, and reword them the same way in both sheets."
                )
            print("Send each rater one sheet and RUBRIC.txt, never key.csv or check_before_sending.csv.")
        else:
            for line in score(arguments.results):
                print(line)
            print(f"Summary: {arguments.results / 'rating' / 'summary.csv'}")
    except RatingError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
