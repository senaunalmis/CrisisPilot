"""Keeps the last ship traffic report in a file, so that it survives a restart.

It is a file and not a database record, because the demo empties its database.
"""
import json
import logging
import os
from datetime import date, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

STORE_FILE = Path(__file__).resolve().parents[2] / ".cache" / "portwatch.json"
DAYS = ("from", "to", "referenceFrom", "referenceTo")


def save_report(report: dict):
    """Failing to save is no reason to hide the report."""
    unfinished = STORE_FILE.with_suffix(".tmp")
    try:
        STORE_FILE.parent.mkdir(parents=True, exist_ok=True)
        unfinished.write_text(json.dumps(report, default=lambda day: day.isoformat()), encoding="utf-8")
        # In one step, so that a stop half way cannot leave a broken file.
        os.replace(unfinished, STORE_FILE)
    except OSError as error:
        logger.warning("The ship traffic could not be saved: %s", type(error).__name__)


def load_report() -> dict | None:
    """The saved report. None when there is none or it cannot be read."""
    try:
        report = json.loads(STORE_FILE.read_text(encoding="utf-8"))
        return {
            **report,
            **{key: date.fromisoformat(report[key]) for key in DAYS},
            "receivedAt": datetime.fromisoformat(report["receivedAt"]),
            "passages": dict(report["passages"]),
        }
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as error:
        logger.warning("The saved ship traffic could not be read: %s", type(error).__name__)
        return None
