"""What a user usually orders, worked out from their own past orders."""

from collections import Counter
from collections.abc import Sequence

from pydantic import BaseModel
from sqlalchemy import select

from app.db.models import Dish, Order, Restaurant
from app.domain.errors import RuleError
from app.services.context import Context
from app.services.order_checks import check_can_order

FEWEST_ORDERS = 2
# Older orders say little about what someone likes now.
MOST_ORDERS_READ = 50

type Basket = frozenset[tuple[str, int]]


class UsualLine(BaseModel):
    dish_id: str
    name: str
    quantity: int


class UsualOrder(BaseModel):
    restaurant_id: str
    restaurant_name: str
    lines: list[UsualLine]
    # At today's prices.
    total: int


async def find_usual(ctx: Context) -> UsualOrder | None:
    """Return the favourite basket from the user's favourite place that can be ordered today.

    A place counts from its second order on, and cancelled orders don't count at all.
    """
    newest_first = (
        await ctx.session.scalars(
            select(Order)
            .where(Order.user_id == ctx.user.id, Order.cancelled_at.is_(None))
            .order_by(Order.placed_at.desc())
            .limit(MOST_ORDERS_READ)
        )
    ).all()
    # Counter lists equal counts in the order they came in, so the newest wins a tie.
    places = Counter(order.restaurant_id for order in newest_first)
    for restaurant_id, orders in places.most_common():
        if orders < FEWEST_ORDERS:
            break
        baskets = Counter(
            basket_of(order) for order in newest_first if order.restaurant_id == restaurant_id
        )
        [(favourite, _)] = baskets.most_common(1)
        if usual := await check_today(ctx, restaurant_id, favourite):
            return usual
    return None


def basket_of(order: Order) -> Basket:
    return frozenset((item["dish_id"], item["quantity"]) for item in order.items)


async def check_today(ctx: Context, restaurant_id: str, basket: Basket) -> UsualOrder | None:
    """Describe a basket as it is today, or return nothing if it couldn't be ordered."""
    restaurant = await ctx.session.get_one(Restaurant, restaurant_id)
    quantities = dict(basket)
    dishes: Sequence[Dish] = (
        await ctx.session.scalars(select(Dish).where(Dish.id.in_(quantities)).order_by(Dish.id))
    ).all()
    if len(dishes) < len(quantities):
        return None
    try:
        check_can_order(ctx, restaurant, dishes, ctx.user)
    except RuleError:
        return None
    return UsualOrder(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        lines=[
            UsualLine(dish_id=dish.id, name=dish.name, quantity=quantities[dish.id])
            for dish in dishes
        ],
        total=sum(dish.price * quantities[dish.id] for dish in dishes),
    )
