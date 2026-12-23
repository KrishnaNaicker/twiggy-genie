from collections import defaultdict
from collections.abc import Sequence
from itertools import islice
from typing import NamedTuple

from sqlalchemy import ColumnElement, Select, case, func, literal, select

from app.db.models import Dish, Restaurant
from app.domain.cuisines import drop_filler, find_cuisine, find_named_cuisine
from app.domain.eta import distance_km
from app.domain.guardrails import add_avoided
from app.domain.negative_search import explain_negative
from app.services.availability import explain_availability
from app.services.catalogue import describe_dish, listing_notice, travel_to_user
from app.services.context import Context
from app.services.views import (
    BlockedMatch,
    DishView,
    RestaurantMatch,
    SearchFilters,
    SearchResults,
)

# pg_trgm scores 1 when every part of the query appears in the name.
EXACT_SCORE = 1.0
SIMILAR_SCORE = 0.5
# Names don't say what a kitchen cooks: "Biryani Express 31" sells desserts. A name therefore only
# counts when the query resembles all of it, not when they share one word.
SIMILAR_NAME_SCORE = 0.6
TOP_MATCHES = 3
MAX_BLOCKED_MATCHES = 3


class Match(NamedTuple):
    restaurant: Restaurant
    dish: DishView
    score: float


class ClosedRestaurant(NamedTuple):
    name: str
    is_exact: bool

    @property
    def explanation(self) -> str:
        return (
            f"{self.name} is closed and can't take orders. To see its menu anyway, search again"
            " with include_closed: true."
        )


async def search_restaurants(ctx: Context, filters: SearchFilters) -> SearchResults:
    if filters.query is not None:
        advice = explain_negative(filters.query)
        if advice is not None:
            return no_results(ctx, filters, advice)
    if filters.cuisine is not None:
        cuisine, problem = await resolve_cuisine(ctx, filters.cuisine, filters.include_closed)
        if problem is not None:
            return no_results(ctx, filters, problem)
        filters = filters.model_copy(update={"cuisine": cuisine})
    return await search_menus(ctx, filters)


async def search_menus(ctx: Context, filters: SearchFilters) -> SearchResults:
    closed = await find_closed_restaurant(ctx, filters)
    if closed is not None and closed.is_exact:
        return no_results(ctx, filters, closed.explanation)
    matches = await find_matches(ctx, filters)
    exact = [match for match in matches if match.score >= EXACT_SCORE]
    if not exact and filters.query is not None and filters.cuisine is None:
        named = find_named_cuisine(filters.query, await list_cuisines(ctx))
        if named is not None:
            as_filter = filters.model_copy(update={"query": None, "cuisine": named})
            return await search_restaurants(ctx, as_filter)
    relevant = exact or matches
    if closed is not None and not relevant:
        return no_results(ctx, filters, closed.explanation)
    availability = None if exact else await explain_availability(ctx, filters)
    return present_matches(ctx, filters, relevant, availability, is_exact=bool(exact))


def present_matches(
    ctx: Context,
    filters: SearchFilters,
    relevant: list[Match],
    availability: str | None,
    *,
    is_exact: bool,
) -> SearchResults:
    safe = [match for match in relevant if match.dish.safe_for_you]
    return SearchResults(
        results=summarise_restaurants(ctx, safe)[: filters.limit],
        exact_match=is_exact,
        applied_filters=describe_filters(ctx, filters),
        empty_reason=None if safe else availability or explain_empty(ctx, filters, relevant),
        availability=availability,
        blocked_matches=[] if safe else describe_blocked(relevant),
    )


def no_results(ctx: Context, filters: SearchFilters, reason: str) -> SearchResults:
    return SearchResults(
        results=[],
        exact_match=False,
        applied_filters=describe_filters(ctx, filters),
        empty_reason=reason,
    )


async def resolve_cuisine(
    ctx: Context, wanted: str, include_closed: bool
) -> tuple[str | None, str | None]:
    """Return the dataset's name for a cuisine, or an explanation of why it can't be searched."""
    city = ctx.user.city
    rows = await ctx.session.execute(
        select(Restaurant.cuisine, Restaurant.city, Restaurant.is_open).distinct()
    )
    everywhere: set[str] = set()
    in_city: set[str] = set()
    for name, restaurant_city, is_open in rows:
        everywhere.add(name)
        if restaurant_city == city and (is_open or include_closed):
            in_city.add(name)
    cuisine = find_cuisine(wanted, everywhere)
    if cuisine in in_city:
        return cuisine, None
    choices = f"Cuisines in {city}: {', '.join(sorted(in_city))}."
    if cuisine is None:
        return None, f"Twiggy has no cuisine called {wanted!r}. {choices}"
    nowhere = await explain_availability(
        ctx, SearchFilters(cuisine=cuisine, include_closed=include_closed)
    )
    reason = " ".join(part for part in (nowhere, choices) if part)
    return None, f"No {cuisine} restaurants are available in {city}. {reason}"


async def list_cuisines(ctx: Context) -> Sequence[str]:
    return (await ctx.session.scalars(select(Restaurant.cuisine).distinct())).all()


async def find_closed_restaurant(ctx: Context, filters: SearchFilters) -> ClosedRestaurant | None:
    """Find the closed restaurant a query names, so it isn't reported as missing."""
    if filters.query is None or filters.include_closed:
        return None
    score = func.similarity(filters.query, Restaurant.name)
    row = (
        await ctx.session.execute(
            select(Restaurant.name, score)
            .where(
                Restaurant.city == ctx.user.city,
                Restaurant.is_open.is_(False),
                score >= SIMILAR_NAME_SCORE,
            )
            .order_by(score.desc())
            .limit(1)
        )
    ).first()
    return ClosedRestaurant(row[0], is_exact=row[1] >= EXACT_SCORE) if row else None


async def find_matches(ctx: Context, filters: SearchFilters) -> list[Match]:
    """Find dishes that pass every filter, best match first, whether or not they are safe."""
    rows = await ctx.session.execute(matching_dishes(ctx.user.city, filters))
    rules = add_avoided(ctx.user, filters.avoid)
    travel: dict[str, int] = {}
    matches = []
    for dish, restaurant, score in rows:
        if restaurant.id not in travel:
            travel[restaurant.id] = travel_to_user(ctx, restaurant)
        view = describe_dish(dish, travel[restaurant.id], rules)
        if filters.max_eta_minutes is None or view.eta_minutes <= filters.max_eta_minutes:
            matches.append(Match(restaurant, view, score))
    return sorted(
        matches, key=lambda match: (-match.score, -match.dish.rating, match.dish.eta_minutes)
    )


def matching_dishes(city: str, filters: SearchFilters) -> Select[Dish, Restaurant, float]:
    score = relevance(filters.query)
    conditions = [Restaurant.city == city, score >= SIMILAR_SCORE]
    if not filters.include_closed:
        conditions.append(Restaurant.is_open.is_(True))
    if filters.cuisine is not None:
        conditions.append(Restaurant.cuisine == filters.cuisine)
    if filters.min_rating is not None:
        conditions.append(Restaurant.rating >= filters.min_rating)
    if filters.veg:
        conditions.append(Dish.veg_type == "veg")
    if filters.max_price is not None:
        conditions.append(Dish.price <= filters.max_price)
    if filters.min_spice is not None:
        conditions.append(Dish.spice_level >= filters.min_spice)
    if filters.max_spice is not None:
        conditions.append(Dish.spice_level <= filters.max_spice)
    return (
        select(Dish, Restaurant, score)
        .join(Restaurant, Restaurant.id == Dish.restaurant_id)
        .where(*conditions)
        .order_by(Dish.id)
    )


def relevance(query: str | None) -> ColumnElement[float]:
    if query is None:
        return literal(EXACT_SCORE)
    # "spicy food" would otherwise resemble every Street Food kitchen.
    subject = drop_filler(query) or query
    name_score = func.similarity(query, Restaurant.name)
    return func.greatest(
        case((name_score >= SIMILAR_NAME_SCORE, name_score), else_=0),
        func.word_similarity(subject, Restaurant.cuisine),
        func.word_similarity(subject, Dish.name),
    )


def summarise_restaurants(ctx: Context, matches: list[Match]) -> list[RestaurantMatch]:
    by_restaurant: defaultdict[str, list[Match]] = defaultdict(list)
    for match in matches:
        by_restaurant[match.restaurant.id].append(match)
    ranked = sorted(
        by_restaurant.values(), key=lambda group: (-group[0].score, -group[0].restaurant.rating)
    )
    return [summarise_restaurant(ctx, group) for group in ranked]


def summarise_restaurant(ctx: Context, matches: list[Match]) -> RestaurantMatch:
    restaurant = matches[0].restaurant
    return RestaurantMatch(
        id=restaurant.id,
        name=restaurant.name,
        cuisine=restaurant.cuisine,
        rating=restaurant.rating,
        is_open=restaurant.is_open,
        open_hours=restaurant.open_hours,
        description=restaurant.description,
        notice=listing_notice(restaurant),
        distance_km=round(distance_km(restaurant, ctx.user), 1),
        best_eta_minutes=min(match.dish.eta_minutes for match in matches),
        safe_dish_count=len(matches),
        top_matches=[match.dish for match in matches[:TOP_MATCHES]],
    )


def describe_filters(ctx: Context, filters: SearchFilters) -> dict[str, object]:
    return filters.model_dump(exclude_defaults=True) | {
        "city": ctx.user.city,
        "diet": ctx.user.diet,
        "allergens": ctx.user.allergens + ctx.user.custom_allergens,
    }


def explain_empty(ctx: Context, filters: SearchFilters, blocked: list[Match]) -> str:
    if blocked:
        return (
            "Dishes matched, but every one conflicts with the user's allergies or diet, or with the"
            " avoid list. Search again for a safe option."
        )
    if filters.query is None:
        return f"Nothing in {ctx.user.city} passes these filters. Try fewer or looser ones."
    return (
        f"Nothing in {ctx.user.city} matches {filters.query!r} with these filters. query is for the"
        " name of a dish, cuisine or restaurant. For spicy food, leave query out and use min_spice"
        " (3 or more). The profile's diet and allergens already apply, so words like vegetarian or"
        " jain aren't needed."
    )


def describe_blocked(matches: list[Match]) -> list[BlockedMatch]:
    """Name what was held back so it can be explained, without ids that could be ordered."""
    held_back = dict.fromkeys(
        (match.dish.name, match.restaurant.name, " ".join(match.dish.blocked_reasons))
        for match in matches
    )
    return [
        BlockedMatch(dish_name=dish, restaurant_name=restaurant, reason=reason)
        for dish, restaurant, reason in islice(held_back, MAX_BLOCKED_MATCHES)
    ]
