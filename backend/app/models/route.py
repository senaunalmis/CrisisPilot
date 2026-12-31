from typing import Annotated

from pydantic import BaseModel, Field


class RouteRequest(BaseModel):
    origin: str
    destination: str
    closed_passages: list[str] = []
    speed_knots: Annotated[float, Field(gt=0, le=50)]
    too_large_for_panama: bool = False
