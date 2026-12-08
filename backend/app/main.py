from fastapi import FastAPI
from app.services.elasticsearch_service import create_index
from app.services.historical_event_service import create_historical_index
from app.routes.analysis import router as analysis_router
from app.routes.dashboard import router as dashboard_router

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

@app.get("/")
def root():
    return {
        "status": "online"
    }

@app.on_event("startup")
def startup():
    create_index()
    create_historical_index()