"""Search over the curated historical events.

They live in their own index, apart from the events that users submit, because
only curated events with sources may serve as evidence.
"""
from datetime import date
from typing import Literal

from elasticsearch.helpers import bulk

from app.models.historical_event import HistoricalEvent
from app.services.elasticsearch_service import es
from app.services.gemini_service import EMBEDDING_DIMENSIONS, embed_texts

HISTORICAL_INDEX = "historical_events"

# "keyword" (BM25) is kept as the comparison condition for the evaluation.
SearchMode = Literal["semantic", "keyword"]


def create_historical_index():
    if not es.indices.exists(index=HISTORICAL_INDEX):
        es.indices.create(
            index=HISTORICAL_INDEX,
            mappings={
                "properties": {
                    # Both search modes use the same text, so they are comparable.
                    "day0_description": {"type": "text"},
                    # Lets the evaluation search only events that began earlier.
                    "start_date": {"type": "date"},
                    "embedding": {
                        "type": "dense_vector",
                        "dims": EMBEDDING_DIMENSIONS,
                        "similarity": "cosine"
                    },
                    "event": {"type": "object", "enabled": False}
                }
            }
        )


def replace_historical_events(events: list[HistoricalEvent]):
    # Embed first: if Gemini fails, the existing index stays untouched.
    vectors = embed_texts(
        [event.day0_description for event in events],
        task_type="RETRIEVAL_DOCUMENT"
    )

    es.indices.delete(index=HISTORICAL_INDEX, ignore_unavailable=True)
    create_historical_index()
    bulk(
        es,
        [
            {
                "_index": HISTORICAL_INDEX,
                "_id": event.id,
                "day0_description": event.day0_description,
                "start_date": event.start_date.isoformat(),
                "embedding": vector,
                "event": event.model_dump(mode="json")
            }
            for event, vector in zip(events, vectors, strict=True)
        ],
        refresh=True
    )


def has_start_dates() -> bool:
    """False for an index loaded before start dates were indexed."""
    mapping = es.indices.get_mapping(index=HISTORICAL_INDEX)
    return "start_date" in mapping[HISTORICAL_INDEX]["mappings"].get("properties", {})


def find_precedents(
    event_text: str,
    mode: SearchMode = "semantic",
    size: int = 3,
    before: date | None = None
) -> list[HistoricalEvent]:
    """The closest events; with before, only events that began before that day."""
    filters = [{"range": {"start_date": {"lt": before.isoformat()}}}] if before else []

    if mode == "semantic":
        [vector] = embed_texts([event_text], task_type="RETRIEVAL_QUERY")
        search = {
            "knn": {
                "field": "embedding",
                "query_vector": vector,
                "k": size,
                "num_candidates": 100,
                "filter": filters
            }
        }
    else:
        search = {"query": {"bool": {
            "must": {"match": {"day0_description": event_text}},
            "filter": filters
        }}}

    result = es.search(
        index=HISTORICAL_INDEX,
        size=size,
        source_includes=["event"],
        **search
    )

    return [
        HistoricalEvent.model_validate(hit["_source"]["event"])
        for hit in result["hits"]["hits"]
    ]


def format_precedents(events: list[HistoricalEvent]) -> str:
    return "\n\n".join(_format_precedent(event) for event in events)


def _format_precedent(event: HistoricalEvent) -> str:
    outcome = event.actual_outcome
    facts = {
        "Duration in days": outcome.duration_days,
        "Observed delay in days": outcome.observed_delay_days,
        "Rerouting": outcome.rerouting,
        "Freight rate change": outcome.freight_rate_change,
        "Mitigations taken": "; ".join(outcome.mitigations_taken),
        "Secondary effects": "; ".join(outcome.secondary_effects)
    }

    return "\n".join([
        f"[{event.id}] {event.name} ({event.start_date}, {event.location})",
        f"Situation at the start: {event.day0_description}",
        *(
            f"{label}: {value}"
            for label, value in facts.items()
            if value not in (None, "")
        )
    ])
