from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class ScenarioRequest(BaseModel):
    """A closure that a person wants to keep. The figures are calculated by the backend."""

    name: Name
    note: Note = ""
    closed_passages: Annotated[list[str], Field(min_length=1, max_length=20)]
    # The event that led to the scenario, if there is one.
    event_id: str | None = None
    # There are no user accounts yet, so the name is given by the person.
    saved_by: Name
