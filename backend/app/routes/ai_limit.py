from datetime import timedelta

from fastapi import Depends

from app.routes.current_user import CurrentUser
from app.services.rate_limiter import RateLimiter

# Every use of the AI model costs money, also when a stolen session or a script asks for it.
ai_uses = RateLimiter(limit=30, window=timedelta(minutes=10))


def count_ai_use(user: CurrentUser):
    ai_uses.use(user["username"])


LIMIT_AI_USE = Depends(count_ai_use)
