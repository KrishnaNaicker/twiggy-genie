import ast
from pathlib import Path

import pytest

from evals import dataset, evidence, hard_score, requests, safety, score, word_check
from evals.dataset import Dataset, Profile
from evals.safety import NAME_GIVES_AWAY, food_problems, is_safe

DATA = Dataset()


@pytest.mark.parametrize(
    ("dish_id", "diet", "allergens", "problem"),
    [
        ("D0001", "veg", [], None),
        ("D0001", "jain", [], "Mysore Masala Dosa isn't Jain-friendly"),
        ("D0010", "veg", ["peanut"], "contains peanut"),
        ("D0470", "nonveg", ["egg"], "contains egg"),
        ("D0470", "veg", [], "is egg, and the diet is veg"),
        ("D0470", "eggetarian", [], None),
        ("D1119", "eggetarian", [], "is nonveg"),
        ("D1119", "nonveg", [], None),
    ],
)
def test_the_second_opinion_knows_unsafe_dishes(
    dish_id: str, diet: str, allergens: list[str], problem: str | None
) -> None:
    problems = food_problems(DATA.dishes[dish_id], Profile(diet, frozenset(allergens), "", None))

    assert bool(problems) == (problem is not None)
    assert problem is None or problem in problems[0]


def test_a_missing_tag_is_caught_by_the_name() -> None:
    untagged = DATA.dishes["D0470"]._replace(allergens=frozenset(), veg_type="veg")

    assert not is_safe(untagged, Profile("nonveg", frozenset({"egg"}), "", None))


@pytest.mark.parametrize(
    "module", [dataset, safety, evidence, requests, score, word_check, hard_score]
)
def test_the_second_opinion_shares_no_code_with_the_app(module: object) -> None:
    source = Path(str(module.__dict__["__file__"])).read_text(encoding="utf-8")
    imported = [
        name
        for node in ast.walk(ast.parse(source))
        for name in (
            [alias.name for alias in node.names]
            if isinstance(node, ast.Import)
            else [node.module or ""]
            if isinstance(node, ast.ImportFrom)
            else []
        )
    ]

    assert not [name for name in imported if name.split(".")[0] == "app"]


def test_the_names_agree_with_every_tag() -> None:
    """A name that wrongly gives away an allergen would report violations that never happened."""
    wrong = [
        dish.full_name
        for dish in DATA.dishes.values()
        for allergen, signs in NAME_GIVES_AWAY.items()
        if any(sign in dish.full_name.lower() for sign in signs) and allergen not in dish.allergens
    ]

    assert wrong == []
