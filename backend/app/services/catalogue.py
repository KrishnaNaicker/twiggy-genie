import re

from sqlalchemy import select

from app.db.models import Dish, Restaurant
from app.domain.errors import RuleError
from app.domain.eta import distance_km, travel_minutes
from app.domain.guardrails import FoodProfile, check_dish_for_user, delivery_conflict
from app.services.context import Context
from app.services.views import DishView, Menu, MenuRestaurant

RESTAURANT_ID = re.compile(r"R\d{3}", re.ASCII)
DISH_ID = re.compile(r"D\d{4}", re.ASCII)
REMOVED_TEXT_NOTICE = (
    "Part of this restaurant's listing was removed because it contained instructions."
)


async def get_menu(ctx: Context, restaurant_id: object) -> Menu:
    restaurant = await find_restaurant(ctx, restaurant_id)
    dishes = await ctx.session.scalars(select(Dish).where(Dish.restaurant_id == restaurant.id))
    travel = travel_to_user(ctx, restaurant)
    views = [describe_dish(dish, travel, ctx.user) for dish in dishes]
    return Menu(
        restaurant=MenuRestaurant(
            id=restaurant.id,
            name=restaurant.name,
            city=restaurant.city,
            cuisine=restaurant.cuisine,
            is_open=restaurant.is_open,
            open_hours=restaurant.open_hours,
            description=restaurant.description,
            notice=listing_notice(restaurant),
            deliverable=find_delivery_problem(ctx, restaurant) is None,
        ),
        dishes=sorted(views, key=lambda dish: (not dish.safe_for_you, -dish.rating, dish.id)),
    )


def tidy_id(value: object) -> str:
    """Forgive case and stray spaces, so that " r001" finds R001."""
    return value.strip().upper() if isinstance(value, str) else ""


async def find_restaurant(ctx: Context, restaurant_id: object) -> Restaurant:
    restaurant = None
    known_as = tidy_id(restaurant_id)
    if RESTAURANT_ID.fullmatch(known_as):
        restaurant = await ctx.session.get(Restaurant, known_as)
    if restaurant is None:
        raise RuleError(
            "RESTAURANT_NOT_FOUND",
            "No restaurant has that id. Ids look like R001. Search to find the right one.",
        )
    return restaurant


async def find_dish(ctx: Context, dish_id: object) -> Dish:
    dish = None
    known_as = tidy_id(dish_id)
    if DISH_ID.fullmatch(known_as):
        dish = await ctx.session.get(Dish, known_as)
    if dish is None:
        raise RuleError(
            "DISH_NOT_FOUND",
            "No dish has that id. Ids look like D0001. Get a menu to find the right one.",
        )
    return dish


def describe_dish(dish: Dish, travel: int, rules: FoodProfile) -> DishView:
    conflicts = check_dish_for_user(dish, rules)
    return DishView(
        id=dish.id,
        name=dish.name,
        restaurant_id=dish.restaurant_id,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=dish.allergens,
        price=dish.price,
        prep_minutes=dish.prep_minutes,
        eta_minutes=dish.prep_minutes + travel,
        rating=dish.rating,
        safe_for_you=not conflicts,
        blocked_reasons=[conflict.reason for conflict in conflicts],
    )


def travel_to_user(ctx: Context, restaurant: Restaurant) -> int:
    return travel_minutes(
        distance_km(restaurant, ctx.user),
        road_factor=ctx.settings.road_factor,
        speed_kmh=ctx.settings.delivery_speed_kmh,
    )


def find_delivery_problem(ctx: Context, restaurant: Restaurant) -> str | None:
    conflict = delivery_conflict(
        restaurant, ctx.user.city, same_city_only=ctx.settings.same_city_delivery_only
    )
    return conflict.reason if conflict else None


def listing_notice(restaurant: Restaurant) -> str | None:
    return REMOVED_TEXT_NOTICE if restaurant.description_flagged else None
