import asyncio
import json
import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
import uvicorn
from fastapi import FastAPI
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import TextContent

from app.__main__ import server_config
from app.agent.model import Model
from app.main import create_app
from app.settings import Settings


class AdjustableClock:
    def __init__(self) -> None:
        self.ahead = timedelta(0)

    def __call__(self) -> datetime:
        return datetime.now(UTC) + self.ahead


class LiveServer:
    def __init__(self, url: str, clock: AdjustableClock, app: FastAPI) -> None:
        self.url = url
        self.clock = clock
        self.app = app

    async def new_token(self, **profile: Any) -> str:
        body = {"diet": "nonveg", "allergens": [], "city": "Bengaluru", "budget": 500} | profile
        async with httpx2.AsyncClient(base_url=self.url) as http:
            response = await http.post("/api/eval/token", json=body)
        assert response.status_code == 200, response.text
        token: str = response.json()["token"]
        return token


class Assistant:
    """A stand-in for someone's AI assistant: a real MCP client session with a bearer token."""

    def __init__(self, client: Client, http: httpx2.AsyncClient) -> None:
        self.client = client
        self.http = http

    async def call(self, tool: str, **arguments: Any) -> dict[str, Any]:
        result = await self.client.call_tool(tool, arguments)
        [content] = result.content
        assert isinstance(content, TextContent)
        assert not result.is_error, content.text
        assert result.structured_content is not None
        output: dict[str, Any] = result.structured_content
        assert json.loads(content.text) == output
        return output

    async def refused(self, tool: str, code: str, **arguments: Any) -> dict[str, Any]:
        result = await self.client.call_tool(tool, arguments)
        [content] = result.content
        assert isinstance(content, TextContent)
        assert result.is_error, content.text
        error: dict[str, Any] = json.loads(content.text)
        assert error["code"] == code, error
        return error

    async def change_profile(self, **changes: Any) -> None:
        """What the user would do on the website's settings page."""
        response = await self.http.patch("/api/me", json=changes)
        assert response.status_code == 200, response.text


@asynccontextmanager
async def run_lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Start and stop an app within one task, which the MCP session manager insists on.

    pytest-asyncio runs a fixture's setup and teardown in different tasks.
    """
    started, stopping = asyncio.Event(), asyncio.Event()

    async def hold_open() -> None:
        async with app.router.lifespan_context(app):
            started.set()
            await stopping.wait()

    lifespan = asyncio.create_task(hold_open())
    await started.wait()
    yield
    stopping.set()
    await lifespan


def free_port() -> int:
    """Pick the port up front, because Genie has to know it to reach /mcp."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


@asynccontextmanager
async def run_server(
    settings: Settings, port: int | None = None, model: Model | None = None
) -> AsyncIterator[LiveServer]:
    clock = AdjustableClock()
    settings = settings.model_copy(update={"port": port or free_port()})
    app = create_app(settings, clock, model)
    server = uvicorn.Server(server_config(app, settings.port))
    serving = asyncio.create_task(server.serve())
    while not server.started:  # noqa: ASYNC110 - uvicorn offers no event to wait for
        await asyncio.sleep(0.01)
    yield LiveServer(f"http://127.0.0.1:{settings.port}", clock, app)
    server.should_exit = True
    await serving


@asynccontextmanager
async def connect(
    server: LiveServer,
    *,
    token: str | None = None,
    path: str = "/mcp",
    mode: str = "auto",
    **profile: Any,
) -> AsyncIterator[Assistant]:
    token = token or await server.new_token(**profile)
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx2.AsyncClient(base_url=server.url, headers=headers, timeout=30) as http:
        transport = streamable_http_client(f"{server.url}{path}", http_client=http)
        async with Client(transport, mode=mode) as client:
            yield Assistant(client, http)
