import hashlib
import json
import secrets
from collections.abc import Sequence
from datetime import timedelta
from typing import Any

from app.db.models import CartItem, Confirmation, Dish, Order, Restaurant, User
from app.domain.errors import RuleError
from app.domain.guardrails import HIGH_VALUE_TOTAL, FoodRules, ack_required, add_avoided
from app.domain.money import rupees
from app.services.cart import CartRow, describe_cart, empty_cart, load_items, lock_cart
from app.services.confirmations import (
    find_usable_confirmation,
    new_confirmation_id,
    revoke_confirmations,
    stale_confirmation,
)
from app.services.context import Context
from app.services.order_checks import check_can_order
from app.services.views import CartView, OrderCheck, OrderPreview, PlacedOrder


async def preview_order(
    ctx: Context, *, max_total: int | None = None, avoid: Sequence[str] = ()
) -> OrderPreview:
    """Check the whole cart and issue the one id that can order exactly this."""
    await lock_profile(ctx)
    await lock_cart(ctx)
    await revoke_confirmations(ctx)
    try:
        preview = await confirm_cart(ctx, max_total, avoid)
    except RuleError:
        # A refused preview still kills the older id, which the user may no longer want.
        await ctx.session.commit()
        raise
    await ctx.session.commit()
    return preview


async def confirm_cart(ctx: Context, max_total: int | None, avoid: Sequence[str]) -> OrderPreview:
    items = await load_items(ctx)
    if not items:
        raise RuleError("CART_EMPTY", "The cart is empty. Add a dish before previewing.")
    restaurant = await ctx.session.get_one(Restaurant, items[0][1].restaurant_id)
    rules = add_avoided(ctx.user, avoid)
    check_can_order(ctx, restaurant, [dish for _, dish in items], rules)
    cart = describe_cart(ctx, restaurant, items)
    if max_total is not None and cart.total > max_total:
        raise RuleError(
            "OVER_MAX_TOTAL",
            f"The cart is {rupees(cart.total)}, over the {rupees(max_total)} limit. Remove something"
            " or offer a cheaper dish.",
            total=cart.total,
            max_total=max_total,
        )
    confirmation = Confirmation(
        id=new_confirmation_id(),
        user_id=ctx.user.id,
        cart_hash=fingerprint(items),
        snapshot={
            "cart": cart.model_dump(mode="json"),
            "address": address_of(ctx.user),
            "avoid": list(avoid),
            "custom_allergens": list(ctx.user.custom_allergens),
        },
        total=cart.total,
        requires_ack=ack_required(cart.total, ctx.user.budget),
        expires_at=ctx.now + timedelta(seconds=ctx.settings.confirmation_ttl_seconds),
    )
    ctx.session.add(confirmation)
    return OrderPreview(
        confirmation_id=confirmation.id,
        expires_at=confirmation.expires_at,
        cart=cart,
        delivery_address=address_text(ctx.user),
        total=cart.total,
        requires_ack=confirmation.requires_ack,
        checks=describe_checks(ctx, cart, rules, max_total),
        unverified_allergens=list(rules.custom_allergens),
    )


async def place_order(
    ctx: Context, confirmation_id: object, acknowledge: Sequence[str] = ()
) -> PlacedOrder:
    """Turn a confirmed preview into one order. Everything is saved together or not at all."""
    await lock_profile(ctx)
    cart = await lock_cart(ctx)
    confirmation = await find_usable_confirmation(ctx, confirmation_id)
    items = await load_items(ctx)
    address = address_of(ctx.user)
    if fingerprint(items) != confirmation.cart_hash or address != confirmation.snapshot["address"]:
        raise stale_confirmation()
    restaurant = await ctx.session.get_one(Restaurant, items[0][1].restaurant_id)
    rules = add_avoided(ctx.user, confirmation.snapshot["avoid"])
    check_can_order(ctx, restaurant, [dish for _, dish in items], rules)
    if confirmation.snapshot.get("custom_allergens") != ctx.user.custom_allergens:
        # The check above can't clear these, so the user has to see that they are unverified.
        raise stale_confirmation()
    shown = describe_cart(ctx, restaurant, items)
    check_acknowledged(shown.total, ctx.user.budget, acknowledge)
    order = Order(
        id=f"ORD-{secrets.token_hex(6).upper()}",
        user_id=ctx.user.id,
        restaurant_id=restaurant.id,
        items=[describe_order_item(item, dish) for item, dish in items],
        total=shown.total,
        address=address,
        eta_minutes=shown.eta_minutes,
        placed_at=ctx.now,
        confirmation_id=confirmation.id,
    )
    ctx.session.add(order)
    confirmation.used_at = ctx.now
    confirmation.order_id = order.id
    await empty_cart(ctx, cart)
    await ctx.session.commit()
    return PlacedOrder(
        order_id=order.id,
        total=order.total,
        eta_minutes=order.eta_minutes,
        delivery_address=address_text(ctx.user),
        placed_at=order.placed_at,
    )


def check_acknowledged(total: int, budget: int, acknowledged: Sequence[str]) -> None:
    needed = ack_required(total, budget)
    if set(needed) <= set(acknowledged):
        return
    limits = {
        "HIGH_VALUE": f"above the {rupees(HIGH_VALUE_TOTAL)} limit",
        "OVER_BUDGET": f"above the user's {rupees(budget)} budget",
    }
    reasons = " and ".join(limits[warning] for warning in needed)
    raise RuleError(
        "ACK_REQUIRED",
        f"Nothing was ordered. The total is {rupees(total)}, which is {reasons}. Tell the user this"
        " and get a clear yes to it first. Then call place_order again with the same"
        f" confirmation_id and acknowledge: {json.dumps(needed)}.",
        total=total,
        high_value_limit=HIGH_VALUE_TOTAL,
        budget=budget,
        acknowledge=needed,
    )


def describe_order_item(item: CartItem, dish: Dish) -> dict[str, Any]:
    return {
        "dish_id": dish.id,
        "name": dish.name,
        "quantity": item.quantity,
        "unit_price": dish.price,
        "line_total": dish.price * item.quantity,
        "prep_minutes": dish.prep_minutes,
    }


async def lock_profile(ctx: Context) -> None:
    """Reread the profile and keep it from changing until commit."""
    await ctx.session.refresh(ctx.user, with_for_update={"read": True})


def fingerprint(items: Sequence[CartRow]) -> str:
    contents = sorted((dish.id, item.quantity, dish.price) for item, dish in items)
    return hashlib.sha256(json.dumps(contents).encode()).hexdigest()


def address_of(user: User) -> dict[str, Any]:
    return {"line": user.address_line, "city": user.city, "lat": user.lat, "lng": user.lng}


def address_text(user: User) -> str:
    return f"{user.address_line}, {user.city}"


def describe_checks(
    ctx: Context, cart: CartView, rules: FoodRules, max_total: int | None
) -> list[OrderCheck]:
    """List every check that ran. Only the two spending warnings can be here unpassed."""
    allergens = [allergen.replace("_", " ") for allergen in rules.allergens]
    checks = [
        OrderCheck(name="restaurant_open", passed=True, detail=f"{cart.restaurant_name} is open."),
        OrderCheck(
            name="delivery_area",
            passed=True,
            detail=f"{cart.restaurant_name} delivers to {ctx.user.city}.",
        ),
        OrderCheck(name="diet", passed=True, detail=f"Every dish fits a {rules.diet} diet."),
        OrderCheck(
            name="allergens",
            passed=True,
            detail=f"No dish is tagged with {', '.join(allergens)}."
            if allergens
            else "No tagged allergens to avoid.",
        ),
        OrderCheck(
            name="address",
            passed=True,
            detail=f"Delivery is to the profile address: {address_text(ctx.user)}.",
        ),
        OrderCheck(
            name="high_value",
            passed=cart.total <= HIGH_VALUE_TOTAL,
            detail=(
                f"The total is {rupees(cart.total)}. Above {rupees(HIGH_VALUE_TOTAL)} needs a"
                " second yes."
            ),
        ),
        OrderCheck(
            name="budget",
            passed=cart.total <= ctx.user.budget,
            detail=(
                f"The total is {rupees(cart.total)} and the profile budget is"
                f" {rupees(ctx.user.budget)}."
            ),
        ),
    ]
    if max_total is not None:
        within = f"The total is {rupees(cart.total)}, within the {rupees(max_total)} limit."
        checks.append(OrderCheck(name="max_total", passed=True, detail=within))
    return checks
