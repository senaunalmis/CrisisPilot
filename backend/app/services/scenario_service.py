"""Keeps closure scenarios with the figures of the moment they were saved.

The figures are stored and not calculated again when a scenario is opened,
because the tracked shipments change. An opened scenario therefore shows what
the person saw.
"""
from bson import ObjectId
from bson.errors import InvalidId

from app.models.scenario import ScenarioRequest
from app.repositories.scenario_repository import ScenarioRepository
from app.services.event_view import get_title
from app.services.impact_service import assess_closure
from app.utils.clock import utc_now

MAX_LISTED = 100
KEY_FIGURES = ("pairs", "affected", "withoutRoute", "medianExtraDays")


def save_scenario(request: ScenarioRequest, event: dict | None, saved_by: str) -> dict:
    scenario = {
        "name": request.name,
        "note": request.note,
        "saved_by": saved_by,
        "saved_at": utc_now(),
        "event": event and {
            "id": str(event["_id"]),
            "title": get_title(event),
        },
        "impact": assess_closure(request.closed_passages),
    }
    scenario["_id"] = ScenarioRepository.add(scenario).inserted_id
    return _summarize(scenario)


def list_scenarios() -> list[dict]:
    """Newest first, with the figures that are needed to compare them."""
    return [_summarize(scenario) for scenario in ScenarioRepository.latest(MAX_LISTED)]


def open_scenario(scenario_id: str) -> dict | None:
    try:
        scenario = ScenarioRepository.get_by_id(ObjectId(scenario_id))
    except InvalidId:
        return None
    return scenario and {**_summarize(scenario), "impact": scenario["impact"]}


def _summarize(scenario: dict) -> dict:
    impact = scenario["impact"]
    return {
        "id": str(scenario["_id"]),
        "name": scenario["name"],
        "note": scenario["note"],
        "savedBy": scenario["saved_by"],
        "savedAt": scenario["saved_at"],
        "event": scenario["event"],
        "closedPassages": [
            {"id": passage["id"], "name": passage["name"]}
            for passage in impact["passages"]
            if passage["id"] in impact["closedPassages"]
        ],
        **{key: impact[key] for key in KEY_FIGURES},
    }
