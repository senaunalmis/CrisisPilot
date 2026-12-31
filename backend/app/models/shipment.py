from datetime import timedelta
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, field_validator

from app.models.passages import PassageList, PortCode
from app.utils.clock import utc_now

MAX_DEPARTURE_DISTANCE = timedelta(days=365)
MAX_NEED_DISTANCE = timedelta(days=730)

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class RouteChoice(BaseModel):
    """One of the calculated routes, named by the passages it goes through."""

    closed_passages: PassageList = []
    passages: PassageList


class DeliveryNeeds(BaseModel):
    """What the destination needs. Both are optional; without them no effect is known."""

    # The delivery is late after this moment.
    needed_by: AwareDatetime | None = None
    # The stock at the destination is used up at this moment.
    stock_until: AwareDatetime | None = None

    @field_validator("needed_by", "stock_until")
    @classmethod
    def within_two_years(cls, value):
        if value and abs(value - utc_now()) > MAX_NEED_DISTANCE:
            raise ValueError("The date must be within two years of today.")
        return value


class ShipmentRequest(RouteChoice, DeliveryNeeds):
    name: ShortText
    origin: PortCode
    destination: PortCode
    # Close to zero, the arrival date would be too far away to calculate.
    speed_knots: Annotated[float, Field(ge=1, le=50)]
    too_large_for_panama: bool = False
    departed_at: AwareDatetime

    @field_validator("departed_at")
    @classmethod
    def within_a_year(cls, value):
        if abs(value - utc_now()) > MAX_DEPARTURE_DISTANCE:
            raise ValueError("The departure must be within one year of today.")
        return value


class RerouteOptionsRequest(BaseModel):
    closed_passages: PassageList = []


class PersonalDecision(BaseModel):
    # The route that the person saw. The decision is refused if it has changed.
    route_version: int
    reason: Reason


class RerouteRequest(RouteChoice, PersonalDecision):
    pass


class AlertReviewRequest(PersonalDecision):
    event_id: Annotated[str, Field(max_length=50)]
