"""Leave-one-out evaluation of the analysis on the historical events.

Each past event is analyzed from its first-day description only, under three
conditions:

    llm_only  no past events are given to the model
    keyword   past events found by keyword search (BM25)
    semantic  past events found by semantic search (embeddings)

All three use the same prompt and the same source check. The event being
tested, and any event that began after it, are never among the past events
given to the model.

Run from the backend directory, with Elasticsearch running and the dataset
loaded (python -m scripts.load_historical_events):

    python -m scripts.run_evaluation                       (all events, 3 repeats)
    python -m scripts.run_evaluation --events EVT-001 --repeats 1

Results are written to eval_results/<time>/:

    runs.csv        one row per analysis, written as the run goes
    outputs.jsonl   the full analyses, for scoring by people
    summary.csv     averages per condition
"""
import argparse
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from app.models.historical_event import HistoricalEvent
from app.services.gemini_service import AnalysisError
from app.services.historical_event_service import find_precedents, has_start_dates
from app.services.simulation_service import analyze_with_precedents
from scripts.load_historical_events import DATASET, read_dataset

CONDITIONS = ("llm_only", "keyword", "semantic")
PRECEDENT_COUNT = 3
# Stop after this many failures in a row: the daily quota is probably used up,
# and the remaining runs would only fail too.
MAX_FAILURES_IN_A_ROW = 3
RESULTS_DIR = Path(__file__).resolve().parent.parent / "eval_results"

RUN_FIELDS = [
    "event_id", "checked", "condition", "repeat", "model", "seconds",
    "precedent_ids", "claims", "supported", "assumption", "invalid",
    "grounding_rate", "claims_citing_past_events",
    "predicted_delay_days", "observed_delay_days", "delay_abs_error",
    "recommended_course", "error",
]


def precedents_for(event: HistoricalEvent, condition: str) -> list[HistoricalEvent]:
    """The closest events that began before the tested one.

    An analyst on the first day of the event could not have known later
    events, so they are never given as past events. The earliest events may
    therefore get fewer than three, or none.
    """
    if condition == "llm_only":
        return []

    found = find_precedents(
        event.day0_description, mode=condition, size=PRECEDENT_COUNT, before=event.start_date
    )
    # Elasticsearch already leaves later events out; checked again here.
    return [item for item in found if item.start_date < event.start_date][:PRECEDENT_COUNT]


def build_row(event: HistoricalEvent, condition: str, repeat: int, result: dict, seconds: float) -> dict:
    grounding = result["grounding"]
    claims = result["key_facts"] + [
        claim for course in result["courses_of_action"] for claim in course["claims"]
    ]
    predicted = (result.get("supply_chain_impact") or {}).get("delay_days")
    observed = event.actual_outcome.observed_delay_days
    course = result["courses_of_action"][result["recommended_course"] - 1]

    return {
        "event_id": event.id,
        "checked": event.checked_by is not None,
        "condition": condition,
        "repeat": repeat,
        "model": result.get("model"),
        "seconds": round(seconds, 1),
        "precedent_ids": ";".join(item["id"] for item in result["precedents"]),
        "claims": grounding["claims"],
        "supported": grounding["supported"],
        "assumption": grounding["assumption"],
        "invalid": grounding["invalid"],
        "grounding_rate": grounding["rate"],
        "claims_citing_past_events": sum(
            any(source.startswith("EVT-") for source in claim["sources"]) for claim in claims
        ),
        "predicted_delay_days": predicted,
        "observed_delay_days": observed,
        # Only where the dataset has a sourced figure to compare with.
        "delay_abs_error": abs(predicted - observed) if predicted is not None and observed is not None else None,
        "recommended_course": course["name"],
        "error": None,
    }


def failed_row(event: HistoricalEvent, condition: str, repeat: int, error: Exception, seconds: float) -> dict:
    row = dict.fromkeys(RUN_FIELDS)
    row.update(
        event_id=event.id,
        checked=event.checked_by is not None,
        condition=condition,
        repeat=repeat,
        seconds=round(seconds, 1),
        error=str(error),
    )
    return row


def _mean_of(rows: list[dict], field: str) -> float | None:
    values = [row[field] for row in rows if row[field] is not None]
    return round(mean(values), 3) if values else None


def summarize(rows: list[dict]) -> list[dict]:
    summary = []
    for condition in CONDITIONS:
        runs = [row for row in rows if row["condition"] == condition]
        if not runs:
            continue
        done = [row for row in runs if row["error"] is None]
        claims = sum(row["claims"] for row in done)
        summary.append({
            "condition": condition,
            "runs": len(runs),
            "failed": len(runs) - len(done),
            # Mean of the per-analysis rates, so each analysis counts the same.
            "mean_grounding_rate": _mean_of(done, "grounding_rate"),
            "supported_share": round(sum(row["supported"] for row in done) / claims, 3) if claims else None,
            "unsupported_share": (
                round(sum(row["assumption"] + row["invalid"] for row in done) / claims, 3) if claims else None
            ),
            "invalid_claims": sum(row["invalid"] for row in done),
            "mean_claims_citing_past_events": _mean_of(done, "claims_citing_past_events"),
            "delay_mae_days": _mean_of(done, "delay_abs_error"),
            "delay_compared": sum(row["delay_abs_error"] is not None for row in done),
            "mean_seconds": _mean_of(done, "seconds"),
        })
    return summary


def run(events: list[HistoricalEvent], conditions: list[str], repeats: int, out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True)
    rows = []
    total = len(events) * len(conditions) * repeats
    failures_in_a_row = 0

    with (out_dir / "runs.csv").open("w", newline="", encoding="utf-8") as runs_file, \
            (out_dir / "outputs.jsonl").open("w", encoding="utf-8") as outputs_file:
        writer = csv.DictWriter(runs_file, fieldnames=RUN_FIELDS)
        writer.writeheader()

        for repeat in range(1, repeats + 1):
            for event in events:
                for condition in conditions:
                    start = time.perf_counter()
                    try:
                        precedents = precedents_for(event, condition)
                        result = analyze_with_precedents(event.day0_description, precedents)
                    except AnalysisError as error:
                        row = failed_row(event, condition, repeat, error, time.perf_counter() - start)
                    else:
                        row = build_row(event, condition, repeat, result, time.perf_counter() - start)
                        outputs_file.write(json.dumps(
                            {"event_id": event.id, "condition": condition, "repeat": repeat, "analysis": result},
                            ensure_ascii=False, default=str
                        ) + "\n")
                        outputs_file.flush()

                    rows.append(row)
                    writer.writerow(row)
                    runs_file.flush()
                    status = row["error"] or f"grounding {row['grounding_rate']}"
                    print(f"[{len(rows)}/{total}] {event.id} {condition} #{repeat}: {status}")

                    failures_in_a_row = failures_in_a_row + 1 if row["error"] else 0
                    if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
                        print(f"Stopped after {failures_in_a_row} failures in a row. Check the quota of the AI model provider.")
                        return _write_summary(rows, out_dir)

    return _write_summary(rows, out_dir)


def _write_summary(rows: list[dict], out_dir: Path) -> list[dict]:
    summary = summarize(rows)
    if summary:
        with (out_dir / "summary.csv").open("w", newline="", encoding="utf-8") as summary_file:
            writer = csv.DictWriter(summary_file, fieldnames=list(summary[0]))
            writer.writeheader()
            writer.writerows(summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Evaluate the analysis on the historical events.")
    parser.add_argument("--events", nargs="*", help="event ids, e.g. EVT-001 EVT-002 (default: all)")
    parser.add_argument("--conditions", nargs="*", choices=CONDITIONS, default=list(CONDITIONS))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--checked-only", action="store_true", help="only events checked by a second person")
    parser.add_argument("--file", type=Path, default=DATASET, help="the dataset (default: data/historical_events.json)")
    arguments = parser.parse_args()

    events = read_dataset(arguments.file)
    if arguments.events:
        unknown = set(arguments.events) - {event.id for event in events}
        if unknown:
            parser.error(f"unknown event ids: {', '.join(sorted(unknown))}")
        events = [event for event in events if event.id in arguments.events]
    if arguments.checked_only:
        events = [event for event in events if event.checked_by]
    if not events:
        parser.error("no events to evaluate")
    if not has_start_dates():
        parser.error("the search index has no start dates; load the events again: python -m scripts.load_historical_events")

    out_dir = RESULTS_DIR / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    summary = run(events, arguments.conditions, arguments.repeats, out_dir)

    unchecked = sum(not event.checked_by for event in events)
    if unchecked:
        print(f"Note: {unchecked} of {len(events)} events are not checked yet; do not report these results.")
    for line in summary:
        print(line)
    print(f"Results: {out_dir}")


if __name__ == "__main__":
    main()
