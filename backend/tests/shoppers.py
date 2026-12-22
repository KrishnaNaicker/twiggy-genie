from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Any

from fastapi import FastAPI
from httpx import AsyncClient

from app.api.rate_limit import RateLimits
from app.services.context import Context

type OpenContext = Callable[[dict[str, str]], AbstractAsyncContextManager[Context]]


def stop_rate_limit_clock(app: FastAPI) -> None:
    """Keep a new minute from starting mid-test, which would reset the limits by chance."""
    limits: RateLimits = app.state.rate_limits
    for limiter in (limits.eval_tokens, limits.signups, limits.logins, limits.logins_per_email):
        limiter.clock = lambda: 0.0


async def new_shopper(client: AsyncClient, **profile: Any) -> dict[str, str]:
    """Create a user through the eval endpoint and return their request headers."""
    body = {"diet": "nonveg", "city": "Bengaluru", "budget": 500} | profile
    response = await client.post("/api/eval/token", json=body)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}
