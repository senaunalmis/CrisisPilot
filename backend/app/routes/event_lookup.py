from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException

from app.repositories.event_repository import EventRepository


def find_event_or_404(event_id: str) -> dict:
    """The stored event, or a 404 response when the id is unknown or malformed."""
    try:
        event = EventRepository.get_by_id(ObjectId(event_id))
    except InvalidId as error:
        raise HTTPException(status_code=404, detail="Event not found.") from error

    if event is None:
        raise HTTPException(status_code=404, detail="Event not found.")
    return event
