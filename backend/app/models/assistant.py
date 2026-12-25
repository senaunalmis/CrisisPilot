from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator

from app.services.route_service import PASSAGES

Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
PassageId = Literal[tuple(PASSAGES)]
PlaceName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class PortMention(BaseModel):
    """A port as the person wrote it, in its usual English name."""

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    country: str | None = None


class ChosenPort(PortMention):
    # Set when the person picked one of several ports with this name.
    code: str | None = None


class Speed(BaseModel):
    """A speed in the unit that the person used. Code converts it."""

    value: float
    unit: Literal["knots", "km/h", "mph", "m/s"]


class _Question(BaseModel):
    intent: Literal["route", "shipments", "events", "other"]
    origin: PortMention | None
    destination: PortMention | None
    closed_passages: list[PassageId]
    # Closed places that the route network cannot close, e.g. the Black Sea.
    other_closures: list[PlaceName]
    # The area that a question about events is limited to.
    place: PlaceName | None

    @field_validator("origin", "destination", mode="before")
    @classmethod
    def needs_a_name(cls, value):
        """A country without a port, as in "from Germany", names no port."""
        return None if isinstance(value, dict) and not value.get("name") else value


class Understanding(_Question):
    """What the AI model read from the message. It holds no results."""

    speed: Speed | None


class AssistantQuery(_Question):
    origin: ChosenPort | None
    destination: ChosenPort | None
    speed_knots: float | None


class MessageRequest(BaseModel):
    message: Message
    # The query of the last answer, so that "and with Suez closed?" is understood.
    previous: AssistantQuery | None = None
