from typing import Annotated

from pydantic import BaseModel, Field

from app.models.passages import PassageList, PortCode


class RouteRequest(BaseModel):
    origin: PortCode
    destination: PortCode
    closed_passages: PassageList = []
    speed_knots: Annotated[float, Field(gt=0, le=50)]
    too_large_for_panama: bool = False
