from typing import Annotated

from fastapi import Cookie, Depends, HTTPException

from app.services.auth_service import find_user

SESSION_COOKIE = "crisispilot_session"
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def require_user(token: SessionToken = None) -> dict:
    """The person who is signed in, or a 401 response."""
    user = find_user(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Sign in first.")
    return user


CurrentUser = Annotated[dict, Depends(require_user)]
