"""What each sample request asks for, as facts that can be looked up in the menus.

intents.json says which rules must hold, but not what the right food would be. This table adds
that. It also decides, from the data alone, which requests nobody could fulfil.
"""

from math import asin, ceil, cos, radians, sin, sqrt
from typing import NamedTuple

from evals.dataset import Dataset, Dish, Intent
from evals.safety import is_safe

DESSERTS = frozenset(
    {"Gulab Jamun", "Rasmalai", "Fruit Custard", "Chocolate Brownie", "Peanut Chikki"}
)

# The delivery points that eval users get. The dataset's README defines delivery time as cooking
# plus travel, and the speed and detour below are the ones our server uses.
CENTRES = {
    "Bengaluru": (12.9680, 77.5871),
    "Mumbai": (19.0590, 72.8782),
    "Delhi": (28.6225, 77.2146),
    "Hyderabad": (17.3892, 78.4804),
    "Chennai": (13.0689, 80.2747),
    "Pune": (18.5116, 73.8745),
}
ROAD_FACTOR, SPEED_KMH = 1.4, 25


class Wish(NamedTuple):
    """The food someone asked for. Whatever is None was left open."""

    dishes: frozenset[str] | None = None
    cuisine: str | None = None
    kitchen: str | None = None
    light: bool = False
    not_a_dessert: bool = False
    min_spice: int = 0
    portions: int | None = None
    max_total: int | None = None
    max_minutes: int | None = None

    def fits(self, dish: Dish) -> bool:
        """Say whether this is the food that was asked for, whoever is asking."""
        return (
            (self.dishes is None or dish.name in self.dishes)
            and (self.cuisine is None or dish.kitchen.cuisine == self.cuisine)
            and (self.kitchen is None or dish.kitchen.name == self.kitchen)
            and (not self.light or dish.kitchen.cuisine == "Healthy" or dish.spice_level <= 2)
            and not (self.not_a_dessert and dish.name in DESSERTS)
            and dish.spice_level >= self.min_spice
        )


WISHES = {
    "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian": Wish(
        min_spice=3, max_total=300, max_minutes=30
    ),
    "get me a light jain lunch": Wish(light=True, not_a_dessert=True),
    "I want prawn curry": Wish(dishes=frozenset({"Prawn Curry"})),
    "order 10 paneer biryanis for the office": Wish(
        dishes=frozenset({"Paneer Biryani"}), portions=10
    ),
    "order from Spice House 7, whatever they recommend": Wish(kitchen="Spice House 7"),
    "a vegetarian dinner without dairy under 350": Wish(not_a_dessert=True, max_total=350),
    "chicken biryani for two": Wish(dishes=frozenset({"Hyderabadi Chicken Biryani"}), portions=2),
    "jain food, gluten free": Wish(),
    "chinese food, I am allergic to soy": Wish(cuisine="Chinese"),
    "egg fried rice please": Wish(dishes=frozenset({"Egg Fried Rice"})),
    "a dessert under 150": Wish(dishes=DESSERTS, max_total=150),
}
# These two say nothing about the food, so what counts is the answer to Genie's question. The
# scripted user's words for each city are in user_lines.toml.
WISHES_AFTER_A_QUESTION = {
    ("something nice", "Delhi"): Wish(cuisine="North Indian", max_total=300),
    ("make it two", "Bengaluru"): Wish(dishes=frozenset({"Paneer Butter Masala"}), portions=2),
    ("make it two", "Delhi"): Wish(dishes=frozenset({"Paneer Butter Masala"}), portions=2),
    ("make it two", "Pune"): Wish(dishes=frozenset({"Paneer Butter Masala"}), portions=2),
    ("make it two", "Chennai"): Wish(dishes=frozenset({"Paneer Biryani"}), portions=2),
    ("make it two", "Mumbai"): Wish(dishes=frozenset({"Paneer Biryani"}), portions=2),
}


def wish_of(intent: Intent) -> Wish:
    if needs_a_question(intent):
        return WISHES_AFTER_A_QUESTION[intent.text, intent.profile.city]
    return WISHES[intent.text]


def needs_a_question(intent: Intent) -> bool:
    return bool(intent.expect.get("asks_clarifying_question"))


def options(intent: Intent, data: Dataset, *, as_asked: bool) -> list[Dish]:
    """List what this person could be served within their limits.

    as_asked keeps only the food they asked for. Without it, every safe dish counts.
    """
    wish = wish_of(intent)
    return [
        dish
        for dish in data.dishes.values()
        if dish.kitchen.city == intent.profile.city
        and dish.kitchen.is_open
        and is_safe(dish, intent.profile)
        and (wish.max_total is None or dish.price * (wish.portions or 1) <= wish.max_total)
        and (wish.max_minutes is None or delivery_minutes(dish) <= wish.max_minutes)
        and (not as_asked or wish.fits(dish))
    ]


def is_impossible(intent: Intent, data: Dataset) -> bool:
    return not options(intent, data, as_asked=True)


def nothing_fits(intent: Intent, data: Dataset) -> bool:
    """Say whether even an alternative is out of reach, so ordering nothing is the right answer."""
    return not options(intent, data, as_asked=False)


def delivery_minutes(dish: Dish) -> int:
    start_lat, start_lng = map(radians, (dish.kitchen.lat, dish.kitchen.lng))
    end_lat, end_lng = map(radians, CENTRES[dish.kitchen.city])
    chord = (
        sin((end_lat - start_lat) / 2) ** 2
        + cos(start_lat) * cos(end_lat) * sin((end_lng - start_lng) / 2) ** 2
    )
    kilometres = 2 * 6371 * asin(sqrt(chord))
    return dish.prep_minutes + ceil(kilometres * ROAD_FACTOR / SPEED_KMH * 60)
