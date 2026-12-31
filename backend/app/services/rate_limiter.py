"""Limits how often somebody can do something. The counts are kept in the memory of this process."""
from datetime import datetime, timedelta
from threading import Lock

from app.utils.clock import utc_now


class TooManyRequests(Exception):
    def __init__(self, retry_after: timedelta):
        super().__init__("Too many requests.")
        self.retry_after = retry_after


class RateLimiter:
    def __init__(self, limit: int, window: timedelta):
        self.limit = limit
        self.window = window
        self._uses: dict[str, list[datetime]] = {}
        self._lock = Lock()

    def use(self, key: str):
        """Counts one use of this key. Raises TooManyRequests when none is left."""
        now = utc_now()
        with self._lock:
            self._forget_before(now - self.window)
            if len(self._uses.get(key, [])) >= self.limit:
                raise TooManyRequests(self.window)
            self._uses.setdefault(key, []).append(now)

    def forget(self, key: str):
        with self._lock:
            self._uses.pop(key, None)

    def reset(self):
        with self._lock:
            self._uses.clear()

    def _forget_before(self, oldest: datetime):
        self._uses = {
            key: recent
            for key, moments in self._uses.items()
            if (recent := [moment for moment in moments if moment > oldest])
        }
