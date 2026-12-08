from fastapi import APIRouter, HTTPException

from app.services.signal_service import analyze_signal, list_signals, refresh_signals

router = APIRouter()

@router.get("/signals")
def get_signals():
    return list_signals()

@router.post("/signals/refresh")
def refresh():
    return refresh_signals()

@router.post("/signals/{signal_id}/analyze")
def analyze(signal_id: str):
    event_id = analyze_signal(signal_id)

    if event_id is None:
        raise HTTPException(status_code=404, detail="News item not found.")

    return {"eventId": event_id}
