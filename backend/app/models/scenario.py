from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.passages import PassageList

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class ScenarioRequest(BaseModel):
    """A closure that a person wants to keep. The figures are calculated by the backend."""

    name: Name
    note: Note = ""
    closed_passages: Annotated[PassageList, Field(min_length=1)]
    # The event that led to the scenario, if there is one.
    event_id: Annotated[str, Field(max_length=50)] | None = None
