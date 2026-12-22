"""The food safety and ordering rules. Every caller, web or MCP, goes through these functions."""

import re
from collections.abc import Iterable, Sequence
from typing import NamedTuple, Protocol

from app.domain.allergens import meaningful_words, normalise_allergens, word_forms
from app.domain.errors import RuleError

MAX_QUANTITY = 20
WHOLE_NUMBER_TEXT = re.compile(r"\d{1,6}(\.0+)?", re.ASCII)
HIGH_VALUE_TOTAL = 2000

ALLOWED_VEG_TYPES = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}
RESTRICTED_LABELS = {"egg": "an egg dish", "nonveg": "non-vegetarian"}

# The dataset never tags fish, so these allergens can only be recognised by dish name.
NAMES_COVERED = {"seafood": {"fish", "prawn", "crab"}}
# These say how a dish is served, so an allergy to "large prawns" mustn't block every large dish.
SIZE_WORDS = {"combo", "large", "regular", "special"}


class DishFacts(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def veg_type(self) -> str: ...
    @property
    def jain_friendly(self) -> bool: ...
    @property
    def allergens(self) -> Sequence[str]: ...


class Kitchen(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def city(self) -> str: ...


class FoodProfile(Protocol):
    @property
    def diet(self) -> str: ...
    @property
    def allergens(self) -> Sequence[str]: ...
    @property
    def custom_allergens(self) -> Sequence[str]: ...


class FoodRules(NamedTuple):
    diet: str
    allergens: Sequence[str]
    custom_allergens: Sequence[str]


class Conflict(NamedTuple):
    code: str
    reason: str


def add_avoided(profile: FoodProfile, avoid: Iterable[str]) -> FoodRules:
    """Add things to avoid for one request. The profile's own rules always stay."""
    known, custom = normalise_allergens(avoid)
    return FoodRules(
        diet=profile.diet,
        allergens=sorted({*profile.allergens, *known}),
        custom_allergens=sorted({*profile.custom_allergens, *custom}),
    )


def check_dish_for_user(dish: DishFacts, profile: FoodProfile) -> list[Conflict]:
    """List every reason this person can't have this dish, allergens first."""
    return allergen_conflicts(dish, profile) + diet_conflicts(dish, profile)


def allergen_conflicts(dish: DishFacts, profile: FoodProfile) -> list[Conflict]:
    tagged = [
        Conflict("ALLERGEN_CONFLICT", f"Contains {allergen.replace('_', ' ')}.")
        for allergen in sorted(set(dish.allergens) & set(profile.allergens))
    ]
    named = [
        Conflict("ALLERGEN_CONFLICT", f"The name suggests it may contain {allergen}.")
        for allergen in profile.custom_allergens
        if name_mentions(dish.name, allergen)
    ]
    return tagged + named


def name_mentions(dish_name: str, custom_allergen: str) -> bool:
    name_words = [word for word in meaningful_words(dish_name) if word not in SIZE_WORDS]
    in_name = {form for word in name_words for form in word_forms(word)}
    return any(
        not in_name.isdisjoint(NAMES_COVERED.get(word, word_forms(word)))
        for word in meaningful_words(custom_allergen)
    )


def diet_conflicts(dish: DishFacts, profile: FoodProfile) -> list[Conflict]:
    if dish.veg_type not in ALLOWED_VEG_TYPES[profile.diet]:
        label = RESTRICTED_LABELS[dish.veg_type]
        reason = f"It's {label}, which doesn't fit a {profile.diet} diet."
        return [Conflict("DIET_CONFLICT", reason)]
    if profile.diet == "jain" and not dish.jain_friendly:
        return [Conflict("DIET_CONFLICT", "It isn't marked Jain-friendly.")]
    return []


def delivery_conflict(
    restaurant: Kitchen, address_city: str, *, same_city_only: bool
) -> Conflict | None:
    """Compare the restaurant with the delivery address. Where the user is doesn't matter."""
    if not same_city_only or restaurant.city == address_city:
        return None
    return Conflict(
        "OUT_OF_DELIVERY_AREA",
        f"{restaurant.name} is in {restaurant.city}, but the delivery address is in"
        f" {address_city}. Choose a restaurant in {address_city}, or change the address in the"
        f" Twiggy profile to one in {restaurant.city}.",
    )


def whole_number(value: object) -> int | None:
    """Read 2, 2.0 or "2" as 2. Assistants send all three."""
    if isinstance(value, str) and WHOLE_NUMBER_TEXT.fullmatch(value.strip()):
        value = float(value)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    # isinstance would let True through as 1.
    return value if type(value) is int else None


def check_quantity(quantity: object) -> int:
    number = whole_number(quantity)
    if number is not None and 1 <= number <= MAX_QUANTITY:
        return number
    raise RuleError(
        "QUANTITY_OUT_OF_RANGE",
        f"Quantity must be a whole number from 1 to {MAX_QUANTITY} per dish.",
        minimum=1,
        maximum=MAX_QUANTITY,
    )


def ack_required(total: int, budget: int) -> list[str]:
    """Name the warnings the user must accept before an order of this size is placed."""
    warnings = []
    if total > HIGH_VALUE_TOTAL:
        warnings.append("HIGH_VALUE")
    if total > budget:
        warnings.append("OVER_BUDGET")
    return warnings
