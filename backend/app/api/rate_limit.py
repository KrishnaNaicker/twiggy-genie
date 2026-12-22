import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from ipaddress import IPv6Address, ip_address, ip_network
from math import ceil

from fastapi import Request

from app.api.errors import ApiError

WINDOW_SECONDS = 60


class RateLimiter:
    """Allow each key a number of requests in any 60 seconds, counted in this process only."""

    def __init__(self, limit: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit = limit
        self.clock = clock
        self.allowed: dict[str, deque[float]] = {}
        self.next_cleanup = 0.0

    def check(self, key: str) -> None:
        """Record a request, or refuse it if the key has used up its last 60 seconds."""
        now = self.clock()
        self.forget_idle_keys(now)
        # Refused requests aren't recorded, so a key never holds more entries than its limit.
        recent = self.allowed.setdefault(key, deque())
        while recent and recent[0] <= now - WINDOW_SECONDS:
            recent.popleft()
        if len(recent) < self.limit:
            recent.append(now)
            return
        retry_after = ceil(recent[0] + WINDOW_SECONDS - now)
        raise ApiError(
            429,
            "RATE_LIMITED",
            f"Too many requests. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )

    def forget_idle_keys(self, now: float) -> None:
        """Once a minute, drop callers who haven't been seen for one, so memory can't build up."""
        if now < self.next_cleanup:
            return
        self.next_cleanup = now + WINDOW_SECONDS
        self.allowed = {
            key: times for key, times in self.allowed.items() if times[-1] > now - WINDOW_SECONDS
        }


@dataclass(frozen=True)
class RateLimits:
    eval_tokens: RateLimiter
    signups: RateLimiter
    logins: RateLimiter
    logins_per_email: RateLimiter


def client_key(request: Request, trusted_header: str | None) -> str:
    """Identify the caller by IP address.

    X-Forwarded-For is never read, because proxies append to whatever the client sent. The
    trusted header must be one the hosting edge overwrites on every request, such as
    Cloudflare's CF-Connecting-IP in front of Render.
    """
    peer = request.client.host if request.client else "unknown"
    if trusted_header is None:
        return peer
    values = request.headers.getlist(trusted_header)
    if len(values) != 1:
        return peer
    try:
        address = ip_address(values[0].strip())
    except ValueError:
        return peer
    # One IPv6 customer usually holds a whole /64, so count it as a single caller.
    if isinstance(address, IPv6Address):
        return str(ip_network((address, 64), strict=False))
    return str(address)
