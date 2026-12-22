from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from app.db.models import Cart, CartItem, Dish, Restaurant
from app.domain.errors import RuleError
from app.domain.guardrails import check_dish_for_user, check_quantity
from app.services.catalogue import find_delivery_problem, find_dish, find_restaurant, travel_to_user
from app.services.context import Context
from app.services.views import AddedToCart, CartLine, CartView


async def view_cart(ctx: Context) -> CartView:
    rows = await ctx.session.execute(
        select(CartItem, Dish)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.user_id == ctx.user.id)
        .order_by(Dish.id)
    )
    items = [(item, dish) for item, dish in rows]
    if not items:
        return CartView()
    restaurant = await ctx.session.get_one(Restaurant, items[0][1].restaurant_id)
    return describe_cart(ctx, restaurant, items)


async def add_to_cart(
    ctx: Context,
    dish_id: object,
    quantity: object = 1,
    *,
    restaurant_id: object = None,
    replace_cart: bool = False,
) -> AddedToCart:
    """Add a dish, or more of it. Another restaurant's cart is only cleared when asked to."""
    amount = check_quantity(quantity)
    dish = await find_dish(ctx, dish_id)
    restaurant = await ctx.session.get_one(Restaurant, dish.restaurant_id)
    if restaurant_id is not None:
        check_dish_is_from(dish, restaurant, await find_restaurant(ctx, restaurant_id))
    check_can_order(ctx, dish, restaurant)
    cart = await lock_cart(ctx)
    if cart.restaurant_id not in (None, restaurant.id):
        await clear_other_restaurant(ctx, cart, restaurant, replace_cart=replace_cart)
    item = await ctx.session.get(CartItem, (ctx.user.id, dish.id))
    if item is None:
        item = CartItem(user_id=ctx.user.id, dish_id=dish.id, quantity=amount)
        ctx.session.add(item)
    else:
        item.quantity = check_quantity(item.quantity + amount)
    cart.restaurant_id = restaurant.id
    cart.updated_at = ctx.now
    await ctx.session.commit()
    return AddedToCart(cart=await view_cart(ctx), added=describe_line(ctx, item, dish))


async def update_cart_item(ctx: Context, dish_id: object, quantity: object) -> CartView:
    """Set how many of a dish are in the cart. Removing is always allowed."""
    removing = type(quantity) is int and quantity == 0
    amount = 0 if removing else check_quantity(quantity)
    dish = await find_dish(ctx, dish_id)
    cart = await lock_cart(ctx)
    item = await ctx.session.get(CartItem, (ctx.user.id, dish.id))
    if item is None:
        raise RuleError("DISH_NOT_FOUND", f"{dish.name} isn't in the cart.")
    if removing:
        await ctx.session.delete(item)
    else:
        restaurant = await ctx.session.get_one(Restaurant, dish.restaurant_id)
        check_can_order(ctx, dish, restaurant)
        item.quantity = amount
    cart.updated_at = ctx.now
    updated = await view_cart(ctx)
    cart.restaurant_id = updated.restaurant_id
    await ctx.session.commit()
    return updated


def check_dish_is_from(dish: Dish, actual: Restaurant, expected: Restaurant) -> None:
    if actual.id != expected.id:
        raise RuleError(
            "DISH_RESTAURANT_MISMATCH",
            f"{dish.id} is {dish.name} from {actual.name} ({actual.id}), not from {expected.name}"
            f" ({expected.id}). Get the menu of {expected.id} for its own dish ids.",
            dish_restaurant_id=actual.id,
        )


def check_can_order(ctx: Context, dish: Dish, restaurant: Restaurant) -> None:
    if not restaurant.is_open:
        raise RuleError(
            "RESTAURANT_CLOSED",
            f"{restaurant.name} is closed and can't take orders. Suggest another restaurant.",
        )
    delivery_problem = find_delivery_problem(ctx, restaurant)
    if delivery_problem is not None:
        raise RuleError("OUT_OF_DELIVERY_AREA", delivery_problem)
    conflicts = check_dish_for_user(dish, ctx.user)
    if conflicts:
        reasons = [conflict.reason for conflict in conflicts]
        raise RuleError(
            conflicts[0].code,
            f"{dish.name} can't be ordered with this profile. {' '.join(reasons)}"
            " Offer a dish marked safe_for_you instead.",
            reasons=reasons,
        )


async def lock_cart(ctx: Context) -> Cart:
    """Hold the user's cart until commit, so that parallel edits apply one after another."""
    await ctx.session.execute(insert(Cart).values(user_id=ctx.user.id).on_conflict_do_nothing())
    return await ctx.session.get_one(Cart, ctx.user.id, with_for_update=True)


async def clear_other_restaurant(
    ctx: Context, cart: Cart, wanted: Restaurant, *, replace_cart: bool
) -> None:
    if not replace_cart:
        current = await ctx.session.get_one(Restaurant, cart.restaurant_id)
        raise RuleError(
            "CART_RESTAURANT_MISMATCH",
            f"The cart holds dishes from {current.name}, and an order can only come from one"
            f" restaurant. Ask the user before replacing it with {wanted.name}, then send"
            " replace_cart: true.",
            cart_restaurant_id=current.id,
        )
    await ctx.session.execute(delete(CartItem).where(CartItem.user_id == ctx.user.id))


def describe_cart(
    ctx: Context, restaurant: Restaurant, items: Sequence[tuple[CartItem, Dish]]
) -> CartView:
    lines = [describe_line(ctx, item, dish) for item, dish in items]
    total = sum(line.line_total for line in lines)
    delivery_problem = find_delivery_problem(ctx, restaurant)
    longest_prep = max(dish.prep_minutes for _, dish in items)
    return CartView(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        lines=lines,
        subtotal=total,
        total=total,
        eta_minutes=None if delivery_problem else longest_prep + travel_to_user(ctx, restaurant),
        deliverable=delivery_problem is None,
        delivery_problem=delivery_problem,
    )


def describe_line(ctx: Context, item: CartItem, dish: Dish) -> CartLine:
    """Judge each dish by today's profile, which may have changed since it was added."""
    conflicts = check_dish_for_user(dish, ctx.user)
    return CartLine(
        dish_id=dish.id,
        name=dish.name,
        quantity=item.quantity,
        unit_price=dish.price,
        line_total=dish.price * item.quantity,
        safe_for_you=not conflicts,
        blocked_reasons=[conflict.reason for conflict in conflicts],
    )
