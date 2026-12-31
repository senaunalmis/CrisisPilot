from fastapi import APIRouter, HTTPException, Request, Response

from app.config.settings import settings
from app.models.auth import SignInRequest
from app.routes.current_user import SESSION_COOKIE, SessionToken
from app.services.auth_service import SESSION_LENGTH, find_user, sign_in, sign_out

router = APIRouter()

# Scripts of a page cannot read the cookie, and other sites cannot make the browser send it.
COOKIE_OPTIONS = {"httponly": True, "samesite": "strict", "secure": settings.secure_cookies}


@router.get("/auth/session")
def get_session(token: SessionToken = None):
    """The person who is signed in, or null."""
    return {"user": find_user(token)}


@router.post("/auth/session")
def create_session(credentials: SignInRequest, request: Request, response: Response):
    address = request.client.host if request.client else "unknown"
    signed_in = sign_in(credentials.username, credentials.password, address)
    if signed_in is None:
        raise HTTPException(status_code=401, detail="The username or the password is wrong.")

    token, user = signed_in
    response.set_cookie(
        SESSION_COOKIE, token, max_age=int(SESSION_LENGTH.total_seconds()), **COOKIE_OPTIONS
    )
    return {"user": user}


@router.delete("/auth/session", status_code=204)
def end_session(response: Response, token: SessionToken = None):
    sign_out(token)
    response.delete_cookie(SESSION_COOKIE, **COOKIE_OPTIONS)
