from datetime import datetime

from app.database.mongodb import db


class EventRepository:

    @staticmethod
    def create(event_data):
        return db.events.insert_one(event_data)

    @staticmethod
    def get_all():
        return list(db.events.find())

    @staticmethod
    def created_since(moment: datetime) -> list[dict]:
        return list(db.events.find({"created_at": {"$gte": moment}}))

    @staticmethod
    def get_by_id(event_id):
        return db.events.find_one({"_id": event_id})
