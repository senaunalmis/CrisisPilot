"""Starts the backend with invented events, apart from the real data.

The demo has a database of its own (crisispilot_demo), which is emptied and
filled again at every start. The real database is not opened. The analyses in it
were written by hand and not by an AI model; the checks on them are the real ones.

Run from the backend directory, with MongoDB running, in place of the normal
backend:

    python -m scripts.demo

Then start the frontend as usual. News is not checked automatically. Analyzing a
new event works too, but needs Elasticsearch and a key, and uses the AI service.
"""
import os
import socket

DEMO_DATABASE = "crisispilot_demo"
# Before the app is imported, because it reads its settings then.
os.environ.update(
    MONGODB_DATABASE=DEMO_DATABASE,
    EVENTS_INDEX=DEMO_DATABASE,
    NEWS_POLL_MINUTES="0",
)

from datetime import datetime, timedelta

import uvicorn
from pymongo.errors import PyMongoError

from app import main as backend
from app.database.mongodb import client, db
from app.models.analysis import ResponseAnalysis
from app.services.auth_service import save_account
from app.services.elasticsearch_service import INDEX_NAME, create_index, es, index_event
from app.services.grounding_service import ground_analysis
from app.utils.clock import utc_now
from scripts.load_historical_events import DATASET, read_dataset

PORT = 8000
MODEL = "demo, written by hand"
# Only for the demo database, which has nothing but invented data.
DEMO_USER = {"username": "demo", "name": "Demo user", "password": "crisispilot-demo"}


def build_analysis(location: dict, risk_score: int, summary: str, courses: list[dict]) -> dict:
    """An analysis as the AI model would return it, checked in the same way."""
    analysis = ResponseAnalysis.model_validate({
        "location": location,
        "risk_score": risk_score,
        "executive_summary": f"DEMO. {summary}",
        "key_facts": [{"statement": summary, "sources": ["EVENT"]}],
        "courses_of_action": courses,
        "recommended_course": 1,
        "recommendation_reason": "DEMO. It avoids the danger, and the extra time is known.",
        "expected_outcome": {
            "delay_reduction_percent": None,
            "cost_saving_percent": None,
            "risk_reduction_percent": 60,
        },
        "top_actions": [
            {"priority": 1, "action": "Contact the ships that are on their way", "owner": "Movement control"},
            {"priority": 2, "action": "Compare the alternative routes", "owner": None},
        ],
        "supply_chain_impact": {"delay_days": 10, "cost_increase_percent": None},
        "recommended_hubs": ["Rotterdam"],
        "secondary_risks": ["Congestion in other ports"],
        "confidence_score": 70,
    })
    precedents = [event for event in read_dataset(DATASET) if event.id in ("EVT-001", "EVT-003")]
    return {
        **ground_analysis(analysis, [event.id for event in precedents]),
        "model": MODEL,
        "precedents": [
            {
                "id": event.id,
                "name": event.name,
                "start_date": event.start_date.isoformat(),
                "sources": [str(url) for url in event.sources],
            }
            for event in precedents
        ],
    }


def build_courses() -> list[dict]:
    """One claim of each kind: supported, without a source, and with an invented source."""
    return [
        {
            "name": "Take another route",
            "description": "Send the ships around the area until the danger is over.",
            "advantages": ["The ships stay out of danger"],
            "disadvantages": ["The voyage takes longer"],
            "risk": "Low",
            "claims": [{"statement": "Ships were also rerouted in 2021.", "sources": ["EVT-001"]}],
        },
        {
            "name": "Wait for an escort",
            "description": "Stop before the area and continue with a naval escort.",
            "advantages": ["The usual route is kept"],
            "disadvantages": ["Nobody knows how long the wait is"],
            "risk": "Medium",
            "claims": [{"statement": "An escort is available within a week.", "sources": []}],
        },
        {
            "name": "Continue as planned",
            "description": "Keep the route and watch the situation.",
            "advantages": ["No delay"],
            "disadvantages": ["The ship can be attacked"],
            "risk": "High",
            "claims": [{"statement": "Most ships passed unharmed in 2030.", "sources": ["EVT-999"]}],
        },
    ]


def build_events(now: datetime) -> list[dict]:
    def event(title, place, latitude, longitude, risk_score, days_ago):
        location = {"name": place, "latitude": latitude, "longitude": longitude}
        summary = f"{title.removeprefix('DEMO: ')} near {place}."
        return {
            "title": title,
            "event_text": f"DEMO. {summary} This event is invented.",
            "source": "Demo",
            "created_at": now - timedelta(days=days_ago),
            "response": build_analysis(location, risk_score, summary, build_courses()),
        }

    return [
        event("DEMO: Missile attack on a container ship", "Bab el-Mandeb", 12.6, 43.3, 90, 1),
        event("DEMO: Attack on a tanker", "Gulf of Suez", 28.4, 33.2, 75, 2),
        event("DEMO: Port strike", "Houston", 29.7, -95.3, 45, 3),
        # Older than 30 days: it must not cause an alert for a shipment.
        event("DEMO: Old attack", "Strait of Malacca", 3.2, 100.6, 85, 40),
    ]


def build_signals(now: datetime) -> list[dict]:
    return [
        {
            "_id": f"demo-{number}",
            "title": f"DEMO: {title}",
            "summary": f"DEMO. {summary}",
            "link": "https://example.com/",
            "source": "Demo",
            "published_at": now - timedelta(hours=number),
            "relevant": True,
            "event_id": None,
        }
        for number, (title, summary) in enumerate([
            ("Storm closes a port", "The port of Valencia is closed for two days because of a storm."),
            ("Dockworkers announce a strike", "Work in the port of Piraeus will stop next week."),
        ], start=1)
    ]


def fill_database(now: datetime):
    # The name is checked, because everything in this database is deleted.
    if db.name != DEMO_DATABASE:
        raise SystemExit(f"The demo refuses to empty the database {db.name}.")
    client.drop_database(DEMO_DATABASE)
    db.events.insert_many(build_events(now))
    db.signals.insert_many(build_signals(now))
    save_account(**DEMO_USER)


def fill_index():
    """Makes the example events searchable, and removes those of earlier starts."""
    if INDEX_NAME != DEMO_DATABASE:
        raise SystemExit(f"The demo refuses to empty the index {INDEX_NAME}.")
    es.indices.delete(index=INDEX_NAME, ignore_unavailable=True)
    create_index()
    for event in db.events.find():
        index_event({
            "event_text": event["event_text"],
            "risk_score": event["response"]["risk_score"],
            "crisis_level": event["response"]["crisis_level"],
            "created_at": event["created_at"].isoformat(),
        })


def check_port():
    """If the normal backend still ran, the browser would go on showing the real data."""
    try:
        socket.create_connection(("localhost", PORT), timeout=1).close()
    except OSError:
        return
    raise SystemExit(
        f"The demo did not start, because port {PORT} is in use. The browser still shows the "
        "backend that runs there, probably with the real data. Stop it with Ctrl+C and try again."
    )


def main():
    check_port()
    try:
        fill_database(utc_now())
    except PyMongoError as error:
        raise SystemExit(
            "MongoDB is not reachable. Start it with: docker start crisispilot-mongo"
        ) from error

    if es.ping():
        fill_index()
    else:
        # Only new analyses and the search need it.
        backend.create_index = backend.create_historical_index = lambda: None
        print("Elasticsearch is not running. Everything works except new analyses and the search.")
    print(f"DEMO with invented events, database {DEMO_DATABASE}. Real data is not touched.")
    print(f"Sign in as {DEMO_USER['username']} with the password {DEMO_USER['password']}")
    uvicorn.run(backend.app, port=PORT)


if __name__ == "__main__":
    main()
