"""Records what a person decided on an analyzed event.

The record keeps what the person saw: the course they chose, what the AI
recommended, the model and how many statements cited a source. This allows
later questions such as how often the recommendation was followed.
"""
from datetime import datetime, timezone

from app.models.decision import DecisionRequest
from app.repositories.decision_repository import DecisionRepository


class DecisionError(Exception):
    """The decision does not fit the analysis of the event."""


def record_decision(event: dict, request: DecisionRequest, decided_by: str) -> dict:
    analysis = event.get("response") or {}
    courses = analysis.get("courses_of_action") or []
    recommended = analysis.get("recommended_course")

    if request.course is not None and request.course > len(courses):
        raise DecisionError("This analysis has no such course of action.")

    decision = {
        "event_id": str(event["_id"]),
        "event_title": event.get("title") or event.get("event_text", "")[:200],
        "decided_at": datetime.now(timezone.utc),
        "decided_by": decided_by,
        "course": request.course,
        "course_name": courses[request.course - 1]["name"] if request.course else None,
        "other_action": request.other_action,
        "reason": request.reason.strip(),
        "recommended_course": recommended,
        # null when the analysis gave no recommendation to follow
        "followed_recommendation": (
            request.course == recommended if recommended is not None else None
        ),
        "analysis_model": analysis.get("model"),
        "grounding_rate": (analysis.get("grounding") or {}).get("rate"),
    }
    result = DecisionRepository.add(decision)
    decision["_id"] = str(result.inserted_id)
    return decision
