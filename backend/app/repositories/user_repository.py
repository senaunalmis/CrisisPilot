from datetime import datetime

from app.database.mongodb import db


class UserRepository:
    """The accounts, by username. They are created with scripts/add_user.py."""

    @staticmethod
    def save(user: dict):
        db.users.replace_one({"_id": user["_id"]}, user, upsert=True)

    @staticmethod
    def get(username: str) -> dict | None:
        return db.users.find_one({"_id": username})


class SessionRepository:
    """Who is signed in. The key is a hash, so the records cannot be used to sign in."""

    @staticmethod
    def add(session: dict):
        db.sessions.insert_one(session)

    @staticmethod
    def get(key: str) -> dict | None:
        return db.sessions.find_one({"_id": key})

    @staticmethod
    def remove(key: str):
        db.sessions.delete_one({"_id": key})

    @staticmethod
    def remove_of_user(username: str):
        db.sessions.delete_many({"username": username})

    @staticmethod
    def remove_expired(now: datetime):
        db.sessions.delete_many({"expires_at": {"$lte": now}})
