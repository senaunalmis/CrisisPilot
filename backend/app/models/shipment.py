from datetime import timedelta
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, field_validator

from app.utils.clock import utc_now

MAX_DEPARTURE_DISTANCE = timedelta(days=365)

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class RouteChoice(BaseModel):
    """One of the calculated routes, named by the passages it goes through."""

    closed_passages: list[str] = []
    passages: list[str]


class ShipmentRequest(RouteChoice):
    name: ShortText
    origin: str
    destination: str
    speed_knots: Annotated[float, Field(gt=0, le=50)]
    departed_at: AwareDatetime

    @field_validator("departed_at")
    @classmethod
    def within_a_year(cls, value):
        if abs(value - utc_now()) > MAX_DEPARTURE_DISTANCE:
            raise ValueError("The departure must be within one year of today.")
        return value


class RerouteOptionsRequest(BaseModel):
    closed_passages: list[str] = []


class PersonalDecision(BaseModel):
    reason: Reason
    # There are no user accounts yet, so the name is given by the person.
    decided_by: ShortText


class RerouteRequest(RouteChoice, PersonalDecision):
    pass


class AlertReviewRequest(PersonalDecision):
    event_id: str
