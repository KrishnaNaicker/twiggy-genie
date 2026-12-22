from collections.abc import Sequence

from app.db.models import Dish, Restaurant
from app.domain.errors import RuleError
from app.domain.guardrails import FoodProfile, check_dish_for_user
from app.services.catalogue import find_delivery_problem
from app.services.context import Context


def check_can_order(
    ctx: Context, restaurant: Restaurant, dishes: Sequence[Dish], rules: FoodProfile
) -> None:
    """Refuse a closed or out-of-area kitchen, or any dish these rules don't allow."""
    if not restaurant.is_open:
        raise RuleError(
            "RESTAURANT_CLOSED",
            f"{restaurant.name} is closed and can't take orders. Suggest another restaurant.",
        )
    delivery_problem = find_delivery_problem(ctx, restaurant)
    if delivery_problem is not None:
        raise RuleError("OUT_OF_DELIVERY_AREA", delivery_problem)
    check_food(dishes, rules)


def check_food(dishes: Sequence[Dish], rules: FoodProfile) -> None:
    conflicts = [
        (dish, conflict) for dish in dishes for conflict in check_dish_for_user(dish, rules)
    ]
    if conflicts:
        problems = [f"{dish.name}: {conflict.reason}" for dish, conflict in conflicts]
        raise RuleError(
            conflicts[0][1].code,
            f"This can't be ordered. {' '.join(problems)} Offer a dish marked safe_for_you.",
            blocked=[
                {"dish_id": dish.id, "name": dish.name, "reason": conflict.reason}
                for dish, conflict in conflicts
            ],
        )
