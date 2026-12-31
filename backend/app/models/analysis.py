from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, computed_field

Score = Annotated[int, Field(ge=0, le=100)]
NonEmptyText = Annotated[str, Field(min_length=1)]
CrisisLevel = Literal["Low", "Medium", "High", "Critical"]
RiskLevel = Literal["Low", "Medium", "High"]

COURSE_COUNT = 3
# The disruption event itself. Past events are cited by their id, e.g. EVT-001.
CURRENT_EVENT_SOURCE = "EVENT"


class RecommendedStrategy(BaseModel):
    name: NonEmptyText
    reason: NonEmptyText


class Claim(BaseModel):
    """A statement of fact and the evidence it rests on.

    An empty source list marks the statement as an assumption.
    """

    statement: NonEmptyText
    sources: list[NonEmptyText]


class CourseOfAction(BaseModel):
    name: NonEmptyText
    description: NonEmptyText
    advantages: list[NonEmptyText]
    disadvantages: list[NonEmptyText]
    risk: RiskLevel
    claims: list[Claim]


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
    key_facts: list[Claim]
    courses_of_action: Annotated[
        list[CourseOfAction],
        Field(min_length=COURSE_COUNT, max_length=COURSE_COUNT)
    ]
    # 1-based number of the course that the model would choose. A person decides.
    recommended_course: Annotated[int, Field(ge=1, le=COURSE_COUNT)]
    recommendation_reason: NonEmptyText
    expected_outcome: ExpectedOutcome
    top_actions: list[PriorityAction]
    supply_chain_impact: SupplyChainImpact
    recommended_hubs: list[str]
    secondary_risks: list[str]
    confidence_score: Score

    @computed_field
    @property
    def recommended_strategy(self) -> RecommendedStrategy:
        """The recommended course in the shape that earlier records use."""
        course = self.courses_of_action[self.recommended_course - 1]
        return RecommendedStrategy(name=course.name, reason=self.recommendation_reason)

    @computed_field
    @property
    def why_not_other_options(self) -> list[str]:
        return [
            f"{course.name}: {'; '.join(course.disadvantages)}"
            for number, course in enumerate(self.courses_of_action, start=1)
            if number != self.recommended_course and course.disadvantages
        ]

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


class AnalysisRequest(BaseModel):
    event: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)]
