import pytest

from app.domain.cuisines import find_cuisine, find_named_cuisine

CUISINES = [
    "Biryani",
    "Chinese",
    "Desserts",
    "Healthy",
    "North Indian",
    "Seafood",
    "South Indian",
    "Street Food",
]


@pytest.mark.parametrize("cuisine", CUISINES)
def test_every_cuisine_finds_itself(cuisine: str) -> None:
    assert find_cuisine(cuisine, CUISINES) == cuisine
    assert find_cuisine(cuisine.upper(), CUISINES) == cuisine


@pytest.mark.parametrize(
    ("typed", "cuisine"),
    [
        ("dessert", "Desserts"),
        ("deserts", "Desserts"),
        ("southindian", "South Indian"),
        ("south indian food", "South Indian"),
        ("north-indian dishes", "North Indian"),
        ("chinese cuisine", "Chinese"),
        ("biriyani", "Biryani"),
        ("sea food", "Seafood"),
        ("street", "Street Food"),
        ("streetfood", "Street Food"),
        ("street-food", "Street Food"),
        ("health food", "Healthy"),
    ],
)
def test_close_forms_are_recognised(typed: str, cuisine: str) -> None:
    assert find_cuisine(typed, CUISINES) == cuisine


@pytest.mark.parametrize(
    "typed", ["mughlai", "italian", "indian", "east indian", "west indian", "food", "!"]
)
def test_other_words_are_not_guessed(typed: str) -> None:
    assert find_cuisine(typed, CUISINES) is None


@pytest.mark.parametrize(
    ("typed", "cuisine"),
    [
        ("streetfood", "Street Food"),
        ("dessert", "Desserts"),
        ("Southindian food", "South Indian"),
        ("biryani", "Biryani"),
        ("Biryani Co", None),
        ("paneer biryani", None),
        ("sweet", None),
    ],
)
def test_only_the_cuisine_itself_counts_as_named(typed: str, cuisine: str | None) -> None:
    assert find_named_cuisine(typed, CUISINES) == cuisine
