"""Genie's own connection to Twiggy's MCP server, the same one any other assistant would open."""

import json
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from typing import Any, Protocol

import httpx2
from mcp import Client, MCPError
from mcp.client.streamable_http import streamable_http_client
from mcp.types import TextContent, Tool

CALL_TIMEOUT_SECONDS = 10


class ToolFailure(Exception):
    """A tool said no. The code and message are written for the assistant to act on."""

    def __init__(self, code: str, message: str, details: Mapping[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = dict(details or {})

    def as_json(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "details": self.details}


class ShopUnavailable(Exception):
    """The MCP server couldn't be reached or didn't answer properly."""


class ToolCaller(Protocol):
    async def call(self, tool: str, **arguments: Any) -> dict[str, Any]: ...


class Shop:
    def __init__(self, client: Client) -> None:
        self.client = client

    async def list_tools(self) -> list[Tool]:
        return (await self.client.list_tools()).tools

    async def call(self, tool: str, **arguments: Any) -> dict[str, Any]:
        try:
            result = await self.client.call_tool(tool, arguments)
        except (MCPError, httpx2.HTTPError, TimeoutError) as error:
            raise ShopUnavailable(tool) from error
        if result.is_error:
            raise read_failure(tool, result.content)
        if result.structured_content is None:
            raise ShopUnavailable(tool)
        output: dict[str, Any] = result.structured_content
        return output


def read_failure(tool: str, content: list[Any]) -> Exception:
    """Rebuild the server's error. A crash there comes back as plain text instead of JSON."""
    text = "".join(block.text for block in content if isinstance(block, TextContent))
    try:
        body = json.loads(text)
        return ToolFailure(body["code"], body["message"], body["details"])
    except (KeyError, TypeError, ValueError):
        return ShopUnavailable(tool)


@asynccontextmanager
async def open_shop(url: str, token: str) -> AsyncIterator[Shop]:
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx2.AsyncClient(headers=headers, timeout=CALL_TIMEOUT_SECONDS) as http:
        transport = streamable_http_client(url, http_client=http)
        async with Client(transport, read_timeout_seconds=CALL_TIMEOUT_SECONDS) as client:
            yield Shop(client)
