from typing import Annotated, Self

from pydantic import BaseModel, Field, model_validator

from app.models.analysis import COURSE_COUNT

Text = Annotated[str, Field(min_length=1, max_length=2000)]


class DecisionRequest(BaseModel):
    """A person's decision on an analyzed event.

    course is the number of the chosen course of action, or null when the
    person rejects all of them and describes another action.
    """

    course: Annotated[int, Field(ge=1, le=COURSE_COUNT)] | None
    other_action: Text | None = None
    reason: Text
    # There are no user accounts yet, so the name is given by the person.
    decided_by: Annotated[str, Field(min_length=1, max_length=100)]

    @model_validator(mode="after")
    def describe_other_action(self) -> Self:
        if self.course is None and not self.other_action:
            raise ValueError("Describe the action when no course of action is chosen.")
        if self.course is not None and self.other_action:
            raise ValueError("Give either a course of action or another action, not both.")
        return self
