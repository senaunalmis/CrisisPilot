from pymongo import UpdateOne

from app.database.mongodb import db


class SignalRepository:
    """News items. relevant is None until the AI model has assessed the item."""

    @staticmethod
    def add_new(signals: list[dict]) -> int:
        if not signals:
            return 0

        # $setOnInsert leaves items that are already stored untouched.
        result = db.signals.bulk_write([
            UpdateOne({"_id": signal["_id"]}, {"$setOnInsert": signal}, upsert=True)
            for signal in signals
        ])
        return result.upserted_count

    @staticmethod
    def get_unassessed() -> list[dict]:
        return list(db.signals.find({"relevant": None}).sort("published_at", -1))

    @staticmethod
    def set_relevance(signal_ids: list[str], relevant: bool):
        db.signals.update_many(
            {"_id": {"$in": signal_ids}},
            {"$set": {"relevant": relevant}}
        )

    @staticmethod
    def get_open(limit: int) -> list[dict]:
        """Items for the analyst: relevant or not assessed yet, newest first."""
        return list(
            db.signals.find({"relevant": {"$ne": False}})
            .sort("published_at", -1)
            .limit(limit)
        )

    @staticmethod
    def get_by_id(signal_id: str) -> dict | None:
        return db.signals.find_one({"_id": signal_id})

    @staticmethod
    def set_event(signal_id: str, event_id: str):
        db.signals.update_one({"_id": signal_id}, {"$set": {"event_id": event_id}})
