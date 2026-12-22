import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from ipaddress import IPv6Address, ip_address, ip_network

from fastapi import Request

from app.api.errors import ApiError

WINDOW_SECONDS = 60


class RateLimiter:
    """Count requests per key in fixed one-minute windows, in this process only."""

    def __init__(self, limit: int, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit = limit
        self.clock = clock
        self.window = 0
        self.counts: Counter[str] = Counter()

    def check(self, key: str) -> None:
        """Record a request and refuse it if the key is over its limit."""
        window, elapsed = divmod(self.clock(), WINDOW_SECONDS)
        if window != self.window:
            self.window = int(window)
            self.counts.clear()
        self.counts[key] += 1
        if self.counts[key] <= self.limit:
            return
        retry_after = WINDOW_SECONDS - int(elapsed)
        raise ApiError(
            429,
            "RATE_LIMITED",
            f"Too many requests. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )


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
