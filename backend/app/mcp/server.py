import json
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context as RequestContext
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, InputRequiredResult, TextContent, Tool
from pydantic import ValidationError

from app.domain.errors import RuleError
from app.mcp.arguments import refuse_server_decisions

IGNORED = "ignored_arguments"
IGNORED_SCHEMA = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Arguments that this tool doesn't have. They had no effect.",
}
MISSING_ARGUMENTS = {
    "confirmation_id": (
        "CONFIRMATION_INVALID",
        "There is no confirmation_id. Call preview_order first, show the user the preview, and"
        " send the id it returns once they say yes.",
    ),
    "restaurant_id": (
        "RESTAURANT_NOT_FOUND",
        "There is no restaurant_id. Call search_restaurants first and send an id from its"
        " results, such as R001.",
    ),
    "dish_id": (
        "DISH_NOT_FOUND",
        "There is no dish_id. Call search_restaurants or get_menu first and send a dish's id,"
        " such as D0001.",
    ),
    "order_id": (
        "ORDER_NOT_FOUND",
        "There is no order_id. Send the one place_order returned, or call track_order without an"
        " id to find the latest order.",
    ),
    "quantity": (
        "QUANTITY_OUT_OF_RANGE",
        "There is no quantity. Send how many of the dish to keep, or 0 to remove it.",
    ),
}


class TwiggyServer(MCPServer):
    """An MCP server whose tool errors carry Twiggy's codes and whose results own up to typos."""

    async def list_tools(self) -> list[Tool]:
        tools = await super().list_tools()
        for tool in tools:
            if tool.output_schema is not None:
                properties = tool.output_schema["properties"] | {IGNORED: IGNORED_SCHEMA}
                tool.output_schema = tool.output_schema | {"properties": properties}
        return tools

    async def call_tool(
        self, name: str, arguments: dict[str, Any], context: RequestContext[Any, Any] | None = None
    ) -> CallToolResult | InputRequiredResult:
        schema = await self.input_schema(name)
        unknown = sorted(arguments.keys() - schema.get("properties", {}).keys())
        # Some assistants send null for every option they don't use.
        given = {
            key: value
            for key, value in arguments.items()
            if value is not None or key in schema.get("required", [])
        }
        try:
            refuse_server_decisions(name, unknown)
            result = await super().call_tool(name, given, context)
        except (RuleError, ToolError) as error:
            failure = describe_failure(error if isinstance(error, RuleError) else error.__cause__)
            if failure is None:
                raise
            return json_result(failure | ({IGNORED: unknown} if unknown else {}), is_error=True)
        if unknown and isinstance(result, CallToolResult) and result.structured_content is not None:
            return json_result(result.structured_content | {IGNORED: unknown}, is_error=False)
        return result

    async def input_schema(self, name: str) -> dict[str, Any]:
        tools = await super().list_tools()
        return next((tool.input_schema for tool in tools if tool.name == name), {})


def describe_failure(cause: BaseException | None) -> dict[str, Any] | None:
    """Word an expected failure as code, message and details. Crashes return None."""
    if isinstance(cause, RuleError):
        return {"code": cause.code, "message": cause.message, "details": cause.details}
    if isinstance(cause, ValidationError):
        return describe_bad_arguments(cause)
    return None


def describe_bad_arguments(cause: ValidationError) -> dict[str, Any]:
    problems = {".".join(map(str, issue["loc"])): issue["msg"] for issue in cause.errors()}
    codes, messages = zip(
        *(
            MISSING_ARGUMENTS.get(field, ("INVALID_REQUEST", f"{field}: {problem}."))
            for field, problem in problems.items()
        ),
        strict=True,
    )
    return {"code": codes[0], "message": " ".join(messages), "details": problems}


def json_result(body: dict[str, Any], *, is_error: bool) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(body, ensure_ascii=False))],
        structured_content=None if is_error else body,
        is_error=is_error,
    )
