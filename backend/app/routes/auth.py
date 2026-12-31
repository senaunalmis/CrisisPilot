from fastapi import APIRouter, HTTPException, Response

from app.config.settings import settings
from app.models.auth import SignInRequest
from app.routes.current_user import SESSION_COOKIE, SessionToken
from app.services.auth_service import (
    ATTEMPT_WINDOW,
    SESSION_LENGTH,
    TooManyAttempts,
    find_user,
    sign_in,
    sign_out,
)

router = APIRouter()

# Scripts of a page cannot read the cookie, and other sites cannot make the browser send it.
COOKIE_OPTIONS = {"httponly": True, "samesite": "strict", "secure": settings.secure_cookies}


@router.get("/auth/session")
def get_session(token: SessionToken = None):
    """The person who is signed in, or null."""
    return {"user": find_user(token)}


@router.post("/auth/session")
def create_session(request: SignInRequest, response: Response):
    try:
        signed_in = sign_in(request.username, request.password)
    except TooManyAttempts as error:
        raise HTTPException(
            status_code=429,
            detail="Too many attempts. Wait a minute and try again.",
            headers={"Retry-After": str(int(ATTEMPT_WINDOW.total_seconds()))},
        ) from error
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
