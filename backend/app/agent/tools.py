"""The tools Genie's model sees: Twiggy's own, minus place_order, plus two that stay in here."""

from typing import Any

from mcp.types import Tool
from pydantic import BaseModel, ConfigDict, Field

from app.domain.chat_limits import Diet, NumberLimit

# Code places orders after a clear yes, and tells the model the profile without being asked.
NOT_FOR_THE_MODEL = {"place_order", "get_profile"}


class SaveLimits(BaseModel):
    """Limits the user just said. Leave out everything they didn't mention."""

    model_config = ConfigDict(extra="forbid")

    avoid: list[str] = Field(
        default=[], description="Allergens or ingredients they can't have, such as dairy."
    )
    diet: Diet | None = Field(default=None, description="Only if stricter than the profile.")
    max_total: int | None = Field(default=None, ge=1, description="Rupees for the whole order.")
    max_dish_price: int | None = Field(
        default=None, ge=1, description="Rupees per dish, for wording like 'under 300 each'."
    )
    max_eta_minutes: int | None = Field(default=None, ge=1, description="Longest delivery time.")
    remove: list[NumberLimit] = Field(
        default=[], description="Price or time limits the user asked to drop."
    )


OWN_TOOLS: list[dict[str, Any]] = [
    {
        "name": "ask_user",
        "description": (
            "Ask the user one short question and end your turn. Only for a request with nothing to"
            " go on: no dish, cuisine, taste, price or time, or 'make it two' with an empty cart."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"question": {"type": "string"}},
            "required": ["question"],
        },
    },
    {
        "name": "save_limits",
        "description": (
            "Save a limit the user said in this chat. Call it before searching. Saved limits apply"
            " to every later search, cart change and preview by themselves. Diet and avoid can only"
            " get stricter, so not fancying a dish today isn't something to avoid."
        ),
        "input_schema": SaveLimits.model_json_schema(),
    },
]

ADD_NOTE = (
    "Add a dish to the cart. Adding a dish that is already there increases its quantity. Unsafe"
    " dishes, closed restaurants, other cities and anything over this chat's limits are refused."
)
PREVIEW_NOTE = (
    "Check the whole cart and show the user the ticket. This ends your turn: the app itself lists"
    " the dishes, total, time and address, asks whether to order, and orders on a clear yes."
)
MESSAGE = {
    "type": "string",
    "description": (
        "One or two short sentences shown above the ticket: why this choice, or what changed."
        " Don't repeat the total or address, and don't ask anything."
    ),
}


def describe_tools(tools: list[Tool]) -> list[dict[str, Any]]:
    """Turn the MCP server's tools into the model's, in an order that never changes."""
    described = [
        adapt(tool.name, tool.description or "", tool.input_schema)
        for tool in sorted(tools, key=lambda tool: tool.name)
        if tool.name not in NOT_FOR_THE_MODEL
    ]
    return described + OWN_TOOLS


def adapt(name: str, description: str, schema: dict[str, Any]) -> dict[str, Any]:
    properties = dict(schema.get("properties", {}))
    required = list(schema.get("required", []))
    if name == "add_to_cart":
        # The chat's limits are checked against the restaurant's menu, so its id is needed.
        description = ADD_NOTE
        properties["restaurant_id"] = {"type": "string", "description": "Such as R001."}
        required.append("restaurant_id")
    if name == "preview_order":
        description, properties, required = PREVIEW_NOTE, {"message": MESSAGE}, ["message"]
    return {
        "name": name,
        "description": description,
        "input_schema": {"type": "object", "properties": properties, "required": required},
    }


def name_ratings(result: dict[str, Any]) -> dict[str, Any]:
    """Say whose rating each one is, because the server calls a dish's and a kitchen's the same."""
    named = dict(result)
    if "results" in result:
        named["results"] = [
            rename_rating(match, "restaurant_rating")
            | {"top_matches": [rename_rating(dish, "dish_rating") for dish in match["top_matches"]]}
            for match in result["results"]
        ]
    if "dishes" in result:
        named["dishes"] = [rename_rating(dish, "dish_rating") for dish in result["dishes"]]
    return named


def rename_rating(view: dict[str, Any], name: str) -> dict[str, Any]:
    return {name if key == "rating" else key: value for key, value in view.items()}
