from pydantic import BaseModel


class SignalTriage(BaseModel):
    """Numbers of the news items that report a logistics disruption."""

    disruptions: list[int]
