from typing import Annotated, Literal

from pydantic import BaseModel, Field, computed_field

Score = Annotated[int, Field(ge=0, le=100)]
NonEmptyText = Annotated[str, Field(min_length=1)]
CrisisLevel = Literal["Low", "Medium", "High", "Critical"]


class RecommendedStrategy(BaseModel):
    name: NonEmptyText
    reason: NonEmptyText


class EventLocation(BaseModel):
    name: NonEmptyText
    latitude: Annotated[float, Field(ge=-90, le=90)]
    longitude: Annotated[float, Field(ge=-180, le=180)]


# Nullable fields below have no default on purpose: the model must state
# explicitly that a value is unknown instead of leaving it out.
class ExpectedOutcome(BaseModel):
    delay_reduction_percent: float | None
    cost_saving_percent: float | None
    risk_reduction_percent: float | None


class SupplyChainImpact(BaseModel):
    delay_days: Annotated[float, Field(ge=0)] | None
    cost_increase_percent: float | None


class PriorityAction(BaseModel):
    priority: Annotated[int, Field(ge=1)]
    action: NonEmptyText
    owner: str | None


class ResponseAnalysis(BaseModel):
    """Validated output of the response simulation."""

    location: EventLocation | None
    risk_score: Score
    executive_summary: NonEmptyText
    recommended_strategy: RecommendedStrategy
    expected_outcome: ExpectedOutcome
    why_not_other_options: list[str]
    top_actions: list[PriorityAction]
    supply_chain_impact: SupplyChainImpact
    recommended_hubs: list[str]
    secondary_risks: list[str]
    confidence_score: Score

    @computed_field
    @property
    def crisis_level(self) -> CrisisLevel:
        """Derived from risk_score so that the two can never disagree."""
        if self.risk_score >= 80:
            return "Critical"
        if self.risk_score >= 60:
            return "High"
        if self.risk_score >= 30:
            return "Medium"
        return "Low"


class SimulationRequest(BaseModel):
    event: str
