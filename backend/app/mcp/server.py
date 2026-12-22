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
MISSING_CODES = {
    "restaurant_id": "RESTAURANT_NOT_FOUND",
    "dish_id": "DISH_NOT_FOUND",
    "quantity": "QUANTITY_OUT_OF_RANGE",
    "confirmation_id": "CONFIRMATION_INVALID",
    "order_id": "ORDER_NOT_FOUND",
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
        problems = {".".join(map(str, issue["loc"])): issue["msg"] for issue in cause.errors()}
        code = next(
            (MISSING_CODES[field] for field in problems if field in MISSING_CODES),
            "INVALID_REQUEST",
        )
        message = " ".join(f"{field}: {problem}." for field, problem in problems.items())
        return {"code": code, "message": message, "details": problems}
    return None


def json_result(body: dict[str, Any], *, is_error: bool) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(body, ensure_ascii=False))],
        structured_content=None if is_error else body,
        is_error=is_error,
    )
