from threading import Event, Thread

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.config.settings import settings
from app.services.elasticsearch_service import create_index
from app.services.gemini_service import AnalysisError
from app.services.historical_event_service import create_historical_index
from app.services.signal_service import poll_signals
from app.routes.analysis import router as analysis_router
from app.routes.assistant import router as assistant_router
from app.routes.dashboard import router as dashboard_router
from app.routes.decisions import router as decisions_router
from app.routes.impact import router as impact_router
from app.routes.incident_reports import router as incident_reports_router
from app.routes.routes import router as routes_router
from app.routes.scenarios import router as scenarios_router
from app.routes.shipments import router as shipments_router
from app.routes.signals import router as signals_router

app = FastAPI(
    title="CrisisPilot"
)

app.include_router(
    analysis_router,
    prefix="/api"
)
app.include_router(
    dashboard_router,
    prefix="/api"
)
app.include_router(
    signals_router,
    prefix="/api"
)
app.include_router(
    routes_router,
    prefix="/api"
)
app.include_router(
    decisions_router,
    prefix="/api"
)
app.include_router(
    impact_router,
    prefix="/api"
)
app.include_router(
    incident_reports_router,
    prefix="/api"
)
app.include_router(
    scenarios_router,
    prefix="/api"
)
app.include_router(
    shipments_router,
    prefix="/api"
)
app.include_router(
    assistant_router,
    prefix="/api"
)

stop_polling = Event()

@app.exception_handler(AnalysisError)
def report_analysis_error(request: Request, error: AnalysisError):
    return JSONResponse(status_code=502, content={"detail": str(error)})

@app.get("/")
def root():
    return {
        "status": "online"
    }

@app.on_event("startup")
def startup():
    create_index()
    create_historical_index()

    if settings.news_poll_minutes > 0:
        stop_polling.clear()
        Thread(
            target=poll_signals,
            args=(settings.news_poll_minutes, stop_polling),
            daemon=True
        ).start()

@app.on_event("shutdown")
def shutdown():
    stop_polling.set()
