"""Short lines for the website's list of steps, such as "Added Pav Bhaji"."""

from typing import Any

from app.domain.chat_limits import ChatLimits
from app.domain.money import rupees


def describe_call(tool: str, arguments: dict[str, Any]) -> str:
    match tool:
        case "search_restaurants":
            wanted = arguments.get("query") or arguments.get("cuisine")
            return f"Searching for {wanted}" if wanted else "Searching for dishes that fit"
        case "get_menu":
            return "Reading a menu"
        case "add_to_cart":
            return "Checking a dish and adding it"
        case "update_cart_item":
            return "Changing the cart"
        case "view_cart":
            return "Looking at the cart"
        case "preview_order":
            return "Checking the whole order and pricing it"
        case "place_order":
            return "Placing the order"
        case "track_order":
            return "Checking on the order"
        case "cancel_order":
            return "Cancelling the order"
        case "save_limits":
            return "Noting your limits"
        case _:
            return "Working on it"


def describe_result(tool: str, result: dict[str, Any]) -> str:
    match tool:
        case "search_restaurants":
            count = len(result["results"])
            city = result["applied_filters"]["city"]
            if count == 0:
                return f"Nothing in {city} fits that"
            places = "1 place" if count == 1 else f"{count} places"
            return f"Looked at {places} in {city} that {'fits' if count == 1 else 'fit'}"
        case "get_menu":
            return f"Read the menu at {result['restaurant']['name']}"
        case "add_to_cart" if result.get("already_done"):
            return f"{result['added']['name']} was already added"
        case "add_to_cart":
            return f"Added {result['added']['name']}"
        case "update_cart_item" if result.get("already_done"):
            return "The cart already had that change"
        case "update_cart_item":
            return f"Cart is now {rupees(result['cart']['total'])}"
        case "view_cart":
            return f"Cart is {rupees(result['cart']['total'])}"
        case "preview_order":
            return f"Every check ran. The total is {rupees(result['total'])}"
        case "place_order":
            return f"Placed order {result['order_id']}"
        case "track_order":
            return f"Order is {result['status'].replace('_', ' ').lower()}"
        case "cancel_order":
            return "Order cancelled"
        case _:
            return describe_limits(ChatLimits.model_validate(result["limits"]))


FAILURES = {
    "ALLERGEN_CONFLICT": "Not safe for you, so it stays out",
    "DIET_CONFLICT": "Doesn't fit your diet, so it stays out",
    "CHAT_LIMIT": "Breaks what you asked for in this chat",
    "NOT_IN_ENGLISH": "One word wasn't clear, so it has to be in English",
    "ALREADY_ADDED": "One like that was already added",
    "OVER_CHAT_LIMIT": "Over your limit, so nothing changed",
    "OVER_MAX_TOTAL": "Over your limit, so nothing changed",
    "RESTAURANT_CLOSED": "That restaurant is closed",
    "OUT_OF_DELIVERY_AREA": "That restaurant doesn't deliver to you",
    "CART_RESTAURANT_MISMATCH": "The cart holds another restaurant's food",
    "CART_EMPTY": "The cart is empty",
    "CONFIRMATION_EXPIRED": "The ticket ran out of time",
    "CONFIRMATION_STALE": "The cart or address changed since the ticket",
    "CONFIRMATION_USED": "This ticket was already ordered",
    "CANCEL_NOT_ALLOWED": "Too late to cancel",
    "CANCEL_NOT_ASKED": "You didn't ask to cancel",
}


def describe_failure(code: str) -> str:
    return FAILURES.get(code, "That didn't work")


def describe_limits(limits: ChatLimits) -> str:
    parts = [
        limits.diet and f"{limits.diet} food",
        limits.avoid and f"no {', no '.join(limits.avoid)}".replace("_", " "),
        limits.max_total and f"under {rupees(limits.max_total)}",
        limits.max_dish_price and f"under {rupees(limits.max_dish_price)} each",
        limits.max_eta_minutes and f"within {limits.max_eta_minutes} min",
    ]
    said = ", ".join(part for part in parts if part)
    return f"Limits for this chat: {said}" if said else "No limits for this chat"
