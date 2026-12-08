from datetime import datetime, timezone

from app.repositories.event_repository import EventRepository
from app.services.elasticsearch_service import index_event
from app.services.simulation_service import simulate_response


def analyze_and_store(event_text: str, **details) -> dict:
    """Analyze an event and store it. details are extra fields such as title."""
    analysis = simulate_response(event_text)
    now = datetime.now(timezone.utc)

    event = {
        "event_text": event_text,
        "response": analysis,
        "created_at": now,
        **details
    }
    EventRepository.create(event)

    index_event({
        "event_text": event_text,
        "risk_score": analysis["risk_score"],
        "crisis_level": analysis["crisis_level"],
        "created_at": now.isoformat()
    })

    return event
