from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Any

from httpx import AsyncClient

from app.services.context import Context

type OpenContext = Callable[[dict[str, str]], AbstractAsyncContextManager[Context]]


async def new_shopper(client: AsyncClient, **profile: Any) -> dict[str, str]:
    """Create a user through the eval endpoint and return their request headers."""
    body = {"diet": "nonveg", "city": "Bengaluru", "budget": 500} | profile
    response = await client.post("/api/eval/token", json=body)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}
