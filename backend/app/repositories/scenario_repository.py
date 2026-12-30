from bson import ObjectId

from app.database.mongodb import db

# The lists are only needed when a scenario is opened.
_WITHOUT_LISTS = {"impact.ports": 0, "impact.shipments": 0}


class ScenarioRepository:
    """Saved closure scenarios. They are only added, never changed or deleted."""

    @staticmethod
    def add(scenario: dict):
        return db.scenarios.insert_one(scenario)

    @staticmethod
    def latest(limit: int) -> list[dict]:
        return list(db.scenarios.find({}, _WITHOUT_LISTS).sort("saved_at", -1).limit(limit))

    @staticmethod
    def get_by_id(scenario_id: ObjectId) -> dict | None:
        return db.scenarios.find_one({"_id": scenario_id})
