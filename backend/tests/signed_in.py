"""A client for the tests that are not about signing in."""
from fastapi.testclient import TestClient

from app.main import app
from app.routes.ai_limit import ai_uses
from app.routes.current_user import require_user

USER = {"username": "sena", "name": "Sena"}


def signed_in_client() -> TestClient:
    app.dependency_overrides[require_user] = lambda: USER
    ai_uses.reset()
    return TestClient(app)
