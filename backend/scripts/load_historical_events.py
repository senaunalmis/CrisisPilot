"""Check the historical event dataset and load it into Elasticsearch.

Run from the backend directory:

    python -m scripts.load_historical_events --check   (only check the file)
    python -m scripts.load_historical_events           (check and load)

Loading replaces the whole historical index with the content of the file.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from app.models.historical_event import HistoricalEvent

DATASET = Path(__file__).resolve().parent.parent / "data" / "historical_events.json"


def read_dataset(path: Path) -> list[HistoricalEvent]:
    events = TypeAdapter(list[HistoricalEvent]).validate_json(path.read_bytes())

    duplicates = [
        event_id
        for event_id, count in Counter(event.id for event in events).items()
        if count > 1
    ]
    if duplicates:
        raise ValueError(f"Duplicate ids: {', '.join(duplicates)}")

    return events


def main():
    parser = argparse.ArgumentParser(description="Load the historical event dataset.")
    parser.add_argument("--check", action="store_true", help="only check the file")
    parser.add_argument("--file", type=Path, default=DATASET)
    arguments = parser.parse_args()

    try:
        events = read_dataset(arguments.file)
    except ValidationError as error:
        for item in error.errors():
            # The first part of the location is the position in the list.
            position, *field = item["loc"] or ("file",)
            entry = f"entry {position + 1}" if isinstance(position, int) else position
            print(f"{entry}, {'.'.join(map(str, field)) or '-'}: {item['msg']}")
        sys.exit("The dataset has errors. Nothing was loaded.")
    except (OSError, ValueError) as error:
        sys.exit(f"{error}. Nothing was loaded.")

    unchecked = [event.id for event in events if not event.checked_by]
    print(f"{len(events)} valid events, {len(unchecked)} not checked by a second person.")
    if unchecked:
        print(f"Not checked: {', '.join(unchecked)}")

    if arguments.check:
        return
    if not events:
        sys.exit("The dataset is empty. Nothing was loaded.")

    # Imported here so that --check works without Gemini and Elasticsearch.
    from app.services.historical_event_service import replace_historical_events

    replace_historical_events(events)
    print("Loaded into Elasticsearch.")


if __name__ == "__main__":
    main()
