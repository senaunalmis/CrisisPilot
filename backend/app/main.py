from contextlib import asynccontextmanager
from threading import Event, Thread

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.config.settings import settings
from app.routes import (
    analysis,
    assistant,
    auth,
    dashboard,
    decisions,
    impact,
    incident_reports,
    routes,
    scenarios,
    shipments,
    signals,
)
from app.routes.current_user import require_user
from app.security import protect
from app.services.elasticsearch_service import create_index
from app.services.gemini_service import AnalysisError
from app.services.historical_event_service import create_historical_index
from app.services.rate_limiter import TooManyRequests
from app.services.signal_service import poll_signals

ROUTES_FOR_SIGNED_IN_USERS = (
    analysis,
    assistant,
    dashboard,
    decisions,
    impact,
    incident_reports,
    routes,
    scenarios,
    shipments,
    signals,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_index()
    create_historical_index()

    stop_polling = Event()
    if settings.news_poll_minutes > 0:
        Thread(
            target=poll_signals, args=(settings.news_poll_minutes, stop_polling), daemon=True
        ).start()
    yield
    stop_polling.set()


app = FastAPI(
    title="CrisisPilot",
    lifespan=lifespan,
    # The description of the API helps developers, but also somebody who looks for a weak point.
    openapi_url="/openapi.json" if settings.api_docs else None,
)
app.middleware("http")(protect)

app.include_router(auth.router, prefix="/api")
for module in ROUTES_FOR_SIGNED_IN_USERS:
    app.include_router(module.router, prefix="/api", dependencies=[Depends(require_user)])


@app.exception_handler(AnalysisError)
def report_analysis_error(request: Request, error: AnalysisError):
    return JSONResponse(status_code=502, content={"detail": str(error)})


@app.exception_handler(TooManyRequests)
def report_too_many_requests(request: Request, error: TooManyRequests):
    seconds = int(error.retry_after.total_seconds())
    return JSONResponse(
        status_code=429,
        content={"detail": f"Too many requests. Try again in {seconds // 60} min."},
        headers={"Retry-After": str(seconds)},
    )


@app.get("/")
def root():
    return {"status": "online"}
