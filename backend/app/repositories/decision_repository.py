from app.database.mongodb import db


class DecisionRepository:
    """The decision log. Decisions are only added, never changed or deleted.

    A new decision on the same event replaces the earlier one as the current
    decision, and the earlier one stays in the log.
    """

    @staticmethod
    def add(decision: dict):
        return db.decisions.insert_one(decision)

    @staticmethod
    def for_event(event_id: str) -> list[dict]:
        return list(db.decisions.find({"event_id": event_id}).sort("decided_at", -1))

    @staticmethod
    def latest(limit: int) -> list[dict]:
        return list(db.decisions.find().sort("decided_at", -1).limit(limit))

    @staticmethod
    def decided_event_ids() -> set[str]:
        return set(db.decisions.distinct("event_id"))
