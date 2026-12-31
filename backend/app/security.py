"""Protects every address of the API, before a route is reached."""
from fastapi import Request
from fastapi.responses import JSONResponse

from app.config.settings import settings

MAX_BODY_BYTES = 1_000_000

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}
if settings.secure_cookies:
    SECURITY_HEADERS["Strict-Transport-Security"] = "max-age=31536000"


async def protect(request: Request, call_next):
    response = _refuse_large_body(request) or await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    return response


def _refuse_large_body(request: Request) -> JSONResponse | None:
    # Without a length, the size is only known after everything was received.
    if "transfer-encoding" in request.headers:
        return JSONResponse(status_code=411, content={"detail": "The length of the request is missing."})
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or int(length) > MAX_BODY_BYTES:
        return JSONResponse(status_code=413, content={"detail": "The request is too large."})
    return None
