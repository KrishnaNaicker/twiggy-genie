"""Say whether a city has a dish or cuisine at all, when a search didn't find it.

Without this, "nothing under ₹150" and "nobody here sells it" look the same, and an assistant offers
to raise a price limit for something that isn't there.
"""

from sqlalchemy import func, select

from app.db.models import Dish, Restaurant
from app.domain.cuisines import drop_filler
from app.domain.guardrails import add_avoided
from app.domain.money import rupees
from app.services.catalogue import describe_dish, travel_to_user
from app.services.context import Context
from app.services.views import SearchFilters

# pg_trgm scores 1 when every part of the query appears in the name.
FULL_MATCH = 1.0
# The one hint that promises something, so it is only true for the diet it was worked out for.
HIDDEN_BY_FILTERS = "but not with these filters"


async def explain_availability(ctx: Context, filters: SearchFilters) -> str | None:
    """Compare a search with every menu, leaving out the filters for price, time, spice and rating.

    None means that no menu in any city has such a dish, so the words probably weren't a dish.
    """
    if filters.query is not None:
        wanted = filters.query
        subject = drop_filler(wanted) or wanted
        is_wanted = func.word_similarity(subject, Dish.name) >= FULL_MATCH
    elif filters.cuisine is not None:
        wanted = f"{filters.cuisine} food"
        is_wanted = Restaurant.cuisine == filters.cuisine
    else:
        return None
    rows = await ctx.session.execute(
        select(Dish, Restaurant)
        .join(Restaurant, Restaurant.id == Dish.restaurant_id)
        .where(is_wanted)
    )
    everywhere = rows.all()
    if not everywhere:
        return None
    city = ctx.user.city
    sold_here = [
        (dish, restaurant)
        for dish, restaurant in everywhere
        if restaurant.city == city and (restaurant.is_open or filters.include_closed)
    ]
    if not sold_here:
        examples = await missing_examples(ctx, filters) if filters.query is None else ""
        return (
            f"No open restaurant in {city} sells {wanted!r} at any price{examples}. That is final:"
            " other filters, other words for it or a higher limit won't find it. Tell the user it"
            " isn't available there, and offer something else."
        )
    rules = add_avoided(ctx.user, filters.avoid)
    views = [
        describe_dish(dish, travel_to_user(ctx, restaurant), rules)
        for dish, restaurant in sold_here
        if dish.veg_type == "veg" or not filters.veg
    ]
    safe = [view for view in views if view.safe_for_you]
    if not safe:
        return (
            f"{city} has {wanted!r}, but at any price all of it conflicts with the user's"
            " allergies or diet, or with the avoid list. A higher limit won't help."
        )
    cheapest = min(view.price for view in safe)
    fastest = min(view.eta_minutes for view in safe)
    return (
        f"{city} has {wanted!r} that is safe for the user, {HIDDEN_BY_FILTERS}. It starts at"
        f" {rupees(cheapest)}, and the fastest takes {fastest} minutes."
    )


async def missing_examples(ctx: Context, filters: SearchFilters) -> str:
    """Name a cuisine's dishes that no other kitchen in the city makes up for.

    An assistant would otherwise look for each of them by name.
    """
    name = func.split_part(Dish.name, " (", 1)
    menus = select(name).join(Restaurant, Restaurant.id == Dish.restaurant_id).distinct()
    of_cuisine = menus.where(Restaurant.cuisine == filters.cuisine)
    in_city = menus.where(Restaurant.city == ctx.user.city)
    if not filters.include_closed:
        in_city = in_city.where(Restaurant.is_open.is_(True))
    missing = (await ctx.session.scalars(of_cuisine.except_(in_city))).all()
    return f", so no {', '.join(sorted(missing))}" if missing else ""
