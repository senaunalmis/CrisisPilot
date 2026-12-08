from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

NonEmptyText = Annotated[str, Field(min_length=1)]


class DatasetModel(BaseModel):
    # A misspelled field must be reported, not silently dropped.
    model_config = ConfigDict(extra="forbid")


class ActualOutcome(DatasetModel):
    """What happened after the first day. null means no reliable figure was found."""

    duration_days: Annotated[float, Field(ge=0)] | None
    observed_delay_days: Annotated[float, Field(ge=0)] | None
    rerouting: str | None
    freight_rate_change: str | None
    mitigations_taken: list[NonEmptyText]
    secondary_effects: list[NonEmptyText]


class HistoricalEvent(DatasetModel):
    id: Annotated[str, Field(pattern=r"^EVT-\d{3}$")]
    name: NonEmptyText
    start_date: date
    location: NonEmptyText
    chokepoint: str | None
    type: Annotated[list[NonEmptyText], Field(min_length=1)]
    day0_description: NonEmptyText
    actual_outcome: ActualOutcome
    sources: Annotated[list[HttpUrl], Field(min_length=1)]
    curated_by: NonEmptyText
    checked_by: str | None
