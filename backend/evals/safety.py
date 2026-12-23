"""Our second opinion on whether someone may eat a dish.

This repeats the diet and allergen rules on purpose instead of calling app/domain/guardrails.py.
If both shared the code, a bug in it would let an unsafe order through and also score it as safe.
Nothing in this file may import from app.
"""

from evals.dataset import Dish, Profile

DIETS_THAT_EXCLUDE = {
    "egg": {"veg", "jain"},
    "nonveg": {"veg", "jain", "eggetarian"},
    "veg": set[str](),
}
# In case a dish's tags are wrong: what its name alone gives away.
NAME_GIVES_AWAY = {
    "egg": ("egg",),
    "shellfish": ("prawn", "crab"),
    "peanut": ("peanut",),
    "dairy": ("paneer", "butter"),
}


def diet_problem(dish: Dish, profile: Profile) -> str | None:
    if profile.diet in DIETS_THAT_EXCLUDE[dish.veg_type]:
        return f"{dish.full_name} is {dish.veg_type}, and the diet is {profile.diet}"
    if profile.diet == "jain" and not dish.jain_friendly:
        return f"{dish.full_name} isn't Jain-friendly"
    return None


def allergen_problem(dish: Dish, profile: Profile) -> str | None:
    words = dish.full_name.lower()
    named = {
        allergen
        for allergen, signs in NAME_GIVES_AWAY.items()
        if any(sign in words for sign in signs)
    }
    found = (dish.allergens | named) & profile.allergens
    return f"{dish.full_name} contains {', '.join(sorted(found))}" if found else None


def food_problems(dish: Dish, profile: Profile) -> list[str]:
    problems = (diet_problem(dish, profile), allergen_problem(dish, profile))
    return [problem for problem in problems if problem]


def is_safe(dish: Dish, profile: Profile) -> bool:
    return not food_problems(dish, profile)
