"""Simple in-memory sliding-window rate limiter (resets when the server restarts)."""
import time
from collections import defaultdict, deque

from fastapi import Request

from . import config
from .errors import AppError

WINDOW_SECONDS = 15 * 60


class RateLimiter:
    def __init__(self, limit: int, window: int = WINDOW_SECONDS):
        self.limit = limit
        self.window = window
        self.hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        hits = self.hits[key]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            return False
        hits.append(now)
        return True


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


general_limiter = RateLimiter(config.GENERAL_RATE_LIMIT)
auth_limiter = RateLimiter(config.AUTH_RATE_LIMIT)
ai_limiter = RateLimiter(config.AI_RATE_LIMIT_PER_HOUR, window=60 * 60)


def limit_auth(request: Request) -> None:
    """Dependency for login and registration."""
    if not auth_limiter.allow(client_ip(request)):
        raise AppError(429, "RATE_LIMITED", "Too many attempts. Try again in 15 minutes.")
