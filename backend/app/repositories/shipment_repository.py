from datetime import datetime

from bson import ObjectId

from app.database.mongodb import db


class ShipmentRepository:
    """Tracked shipments. They are closed, never deleted."""

    @staticmethod
    def add(shipment: dict):
        return db.shipments.insert_one(shipment)

    @staticmethod
    def get_open() -> list[dict]:
        return list(db.shipments.find({"closed_at": None}).sort("created_at", -1))

    @staticmethod
    def get_open_by_id(shipment_id: ObjectId) -> dict | None:
        return db.shipments.find_one({"_id": shipment_id, "closed_at": None})

    @staticmethod
    def add_review(shipment_id: ObjectId, review: dict):
        db.shipments.update_one({"_id": shipment_id}, {"$push": {"reviews": review}})

    @staticmethod
    def replace_route(shipment: dict, route: dict, change: dict) -> bool:
        """False when somebody else changed the route in the meantime."""
        result = db.shipments.update_one(
            {
                "_id": shipment["_id"],
                "closed_at": None,
                "route_changes": {"$size": len(shipment["route_changes"])},
            },
            {"$set": {"route": route}, "$push": {"route_changes": change}},
        )
        return result.modified_count == 1

    @staticmethod
    def close(shipment_id: ObjectId, closed_at: datetime):
        db.shipments.update_one({"_id": shipment_id}, {"$set": {"closed_at": closed_at}})
