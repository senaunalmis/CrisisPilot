"""Accounts and sessions. Only hashes of passwords and session tokens are stored."""
import hashlib
import hmac
import re
import secrets
from datetime import timedelta

from app.models.auth import MAX_PASSWORD_LENGTH
from app.repositories.user_repository import SessionRepository, UserRepository
from app.services.rate_limiter import RateLimiter
from app.utils.clock import utc_now

SESSION_LENGTH = timedelta(days=7)
MIN_PASSWORD_LENGTH = 10
USERNAME_PATTERN = re.compile(r"[a-z0-9._-]{2,50}")
# Recommended by OWASP for scrypt. Stored with each hash, so that they can be raised later.
SCRYPT = {"n": 2**14, "r": 8, "p": 5}

ATTEMPT_WINDOW = timedelta(minutes=1)
# Counted together with the address, so that a stranger cannot lock somebody else out.
account_attempts = RateLimiter(limit=5, window=ATTEMPT_WINDOW)
# Hashing a password is slow on purpose, so one address must not ask for it without end.
address_attempts = RateLimiter(limit=30, window=ATTEMPT_WINDOW)


class AccountError(ValueError):
    """The account cannot be saved like this."""


def normalize_username(username: str) -> str:
    return username.strip().lower()


def save_account(username: str, name: str, password: str):
    """Creates the account, or changes its name and password and ends its sessions."""
    username, name = normalize_username(username), name.strip()
    if not USERNAME_PATTERN.fullmatch(username):
        raise AccountError("Use 2 to 50 of these for the username: a-z, 0-9, dot, hyphen, underscore.")
    if not 1 <= len(name) <= 100:
        raise AccountError("The name must have 1 to 100 characters.")
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise AccountError(
            f"The password must have {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters."
        )

    UserRepository.save({"_id": username, "name": name, "password": _hash_password(password)})
    SessionRepository.remove_of_user(username)


def sign_in(username: str, password: str, address: str) -> tuple[str, dict] | None:
    """The token of a new session and its user. None when the username or password is wrong.

    Raises TooManyRequests when somebody may be guessing the password.
    """
    username = normalize_username(username)
    attempt = f"{address} {username}"
    address_attempts.use(address)
    account_attempts.use(attempt)
    user = UserRepository.get(username)
    # An unknown username takes as long as a wrong password, so the time does not give it away.
    stored = user["password"] if user else _UNKNOWN_USER
    if not _matches(password, stored) or user is None:
        return None

    account_attempts.forget(attempt)
    now, token = utc_now(), secrets.token_urlsafe(32)
    SessionRepository.remove_expired(now)
    SessionRepository.add({
        "_id": _hash_token(token), "username": username, "expires_at": now + SESSION_LENGTH,
    })
    return token, present_user(user)


def find_user(token: str | None) -> dict | None:
    session = SessionRepository.get(_hash_token(token)) if token else None
    if session is None or session["expires_at"] <= utc_now():
        return None
    user = UserRepository.get(session["username"])
    return present_user(user) if user else None


def sign_out(token: str | None):
    if token:
        SessionRepository.remove(_hash_token(token))


def present_user(user: dict) -> dict:
    return {"username": user["_id"], "name": user["name"]}


def _hash_password(password: str) -> dict:
    salt = secrets.token_bytes(16)
    return {**SCRYPT, "salt": salt, "hash": hashlib.scrypt(password.encode(), salt=salt, **SCRYPT)}


def _matches(password: str, stored: dict) -> bool:
    cost = {key: stored[key] for key in SCRYPT}
    return hmac.compare_digest(
        hashlib.scrypt(password.encode(), salt=stored["salt"], **cost), stored["hash"]
    )


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


_UNKNOWN_USER = _hash_password(secrets.token_urlsafe(32))
