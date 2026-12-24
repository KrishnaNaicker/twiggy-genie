"""Short lines for the website's list of steps, such as "Added Pav Bhaji"."""

from typing import Any

from app.agent.words import ENGLISH, Words
from app.domain.chat_limits import ChatLimits
from app.domain.money import rupees

RUNNING = {
    "get_menu": "reading_menu",
    "add_to_cart": "adding",
    "update_cart_item": "changing_cart",
    "view_cart": "looking_at_cart",
    "preview_order": "checking_order",
    "place_order": "placing",
    "track_order": "tracking",
    "cancel_order": "cancelling",
    "save_limits": "noting_limits",
}


def describe_call(tool: str, arguments: dict[str, Any], words: Words = ENGLISH) -> str:
    if tool == "search_restaurants":
        wanted = arguments.get("query") or arguments.get("cuisine")
        return words("searching_for", wanted=wanted) if wanted else words("searching")
    return words(RUNNING.get(tool, "working"))


def describe_result(tool: str, result: dict[str, Any], words: Words = ENGLISH) -> str:
    match tool:
        case "search_restaurants":
            count = len(result["results"])
            line = "found_none" if count == 0 else "found_one" if count == 1 else "found_many"
            return words(line, count=count, city=result["applied_filters"]["city"])
        case "get_menu":
            return words("read_menu", place=result["restaurant"]["name"])
        case "add_to_cart":
            line = "added_before" if result.get("already_done") else "added"
            return words(line, dish=result["added"]["name"])
        case "update_cart_item" if result.get("already_done"):
            return words("changed_before")
        case "update_cart_item":
            return words("cart_is_now", total=rupees(result["cart"]["total"]))
        case "view_cart":
            return words("cart_is", total=rupees(result["cart"]["total"]))
        case "preview_order":
            return words("checked", total=rupees(result["total"]))
        case "place_order":
            return words("placed_step", order_id=result["order_id"])
        case "track_order":
            return words("order_status", status=result["status"].replace("_", " ").lower())
        case "cancel_order":
            return words("cancelled")
        case _:
            return describe_limits(ChatLimits.model_validate(result["limits"]), words)


def describe_failure(code: str, words: Words = ENGLISH) -> str:
    line = f"failed_{code}"
    return words(line if line in words.lines else "failed")


def describe_limits(limits: ChatLimits, words: Words = ENGLISH) -> str:
    parts = []
    if limits.diet:
        parts.append(words("limit_diet", diet=limits.diet))
    parts += [words("limit_avoid", name=name.replace("_", " ")) for name in limits.avoid]
    if limits.max_total:
        parts.append(words("limit_total", amount=rupees(limits.max_total)))
    if limits.max_dish_price:
        parts.append(words("limit_each", amount=rupees(limits.max_dish_price)))
    if limits.max_eta_minutes:
        parts.append(words("limit_minutes", minutes=limits.max_eta_minutes))
    return words("limits", limits=", ".join(parts)) if parts else words("no_limits")
