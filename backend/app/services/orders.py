import re

from sqlalchemy import Select, select

from app.db.models import Order, Restaurant
from app.domain.errors import RuleError
from app.domain.order_status import OrderTiming, Progress, order_progress
from app.services.context import Context
from app.services.views import (
    CancelledOrder,
    OrderStatus,
    OrderStep,
    PastOrder,
    PastOrderLine,
)

MOST_LISTED = 20
ORDER_ID = re.compile(r"ORD-[A-Za-z0-9_-]{1,40}", re.ASCII)


async def track_order(ctx: Context, order_id: object = None) -> OrderStatus:
    """Report on one order, or on the user's latest when no id is given."""
    query = own_orders(ctx).order_by(Order.placed_at.desc()).limit(1)
    if order_id is not None:
        query = own_order(ctx, order_id)
    order = await ctx.session.scalar(query)
    if order is None:
        raise order_not_found(order_id)
    progress = read_progress(ctx, order)
    return OrderStatus(
        order_id=order.id,
        status=progress.status,
        timeline=[OrderStep(status=step.status, at=step.at) for step in progress.timeline],
        eta_minutes=order.eta_minutes,
        minutes_remaining=progress.minutes_remaining,
        cancellable=progress.cancellable,
    )


async def list_orders(ctx: Context) -> list[PastOrder]:
    """Return the user's latest orders, newest first, for the website."""
    rows = await ctx.session.execute(
        select(Order, Restaurant.name)
        .join(Restaurant, Restaurant.id == Order.restaurant_id)
        .where(Order.user_id == ctx.user.id)
        .order_by(Order.placed_at.desc())
        .limit(MOST_LISTED)
    )
    return [describe_past_order(ctx, order, restaurant) for order, restaurant in rows]


def describe_past_order(ctx: Context, order: Order, restaurant_name: str) -> PastOrder:
    progress = read_progress(ctx, order)
    return PastOrder(
        order_id=order.id,
        restaurant_name=restaurant_name,
        lines=[PastOrderLine.model_validate(item) for item in order.items],
        total=order.total,
        delivery_address=f"{order.address['line']}, {order.address['city']}",
        placed_at=order.placed_at,
        status=progress.status,
        minutes_remaining=progress.minutes_remaining,
        cancellable=progress.cancellable,
    )


async def cancel_order(ctx: Context, order_id: object) -> CancelledOrder:
    order = await ctx.session.scalar(own_order(ctx, order_id).with_for_update())
    if order is None:
        raise order_not_found(order_id)
    progress = read_progress(ctx, order)
    if not progress.cancellable:
        raise RuleError(
            "CANCEL_NOT_ALLOWED",
            f"This order is {progress.status}. Orders can only be cancelled before the kitchen"
            " starts preparing them.",
            status=progress.status,
        )
    order.cancelled_at = ctx.now
    await ctx.session.commit()
    return CancelledOrder(order_id=order.id)


def own_orders(ctx: Context) -> Select[Order]:
    return select(Order).where(Order.user_id == ctx.user.id)


def own_order(ctx: Context, order_id: object) -> Select[Order]:
    if not isinstance(order_id, str) or not ORDER_ID.fullmatch(order_id):
        raise order_not_found(order_id)
    return own_orders(ctx).where(Order.id == order_id)


def order_not_found(order_id: object) -> RuleError:
    if order_id is None:
        return RuleError("ORDER_NOT_FOUND", "This user hasn't placed any orders yet.")
    return RuleError("ORDER_NOT_FOUND", "This user has no order with that id.")


def read_progress(ctx: Context, order: Order) -> Progress:
    timing = OrderTiming(
        placed_at=order.placed_at,
        prep_minutes=max(item["prep_minutes"] for item in order.items),
        eta_minutes=order.eta_minutes,
        cancelled_at=order.cancelled_at,
    )
    return order_progress(timing, ctx.now, ctx.settings.simulator_speed)
