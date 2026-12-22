import pytest

from app.domain.negative_search import explain_negative
from seed.load import DATASET, read_rows


@pytest.mark.parametrize(
    ("query", "avoided"),
    [
        ("no peanuts", '["peanuts"]'),
        ("without egg", '["egg"]'),
        ("eggless", '["egg"]'),
        ("gluten free", '["gluten"]'),
        ("gluten-free", '["gluten"]'),
        ("dairyfree", '["dairy"]'),
        ("nut free dessert", '["nut"]'),
        ("free from soy", '["soy"]'),
        ("paneer without nuts", '["nuts"]'),
        ("spicy food but no peanuts", '["peanuts"]'),
        ("no onion no garlic", '["onion", "garlic"]'),
        ("nothing with egg or milk", '["egg", "milk"]'),
        ("don't want any prawns please", '["prawns"]'),
        ("allergic to peanuts", '["peanuts"]'),
        ("peanut allergy", '["peanut"]'),
    ],
)
def test_things_to_leave_out_point_to_avoid(query: str, avoided: str) -> None:
    advice = explain_negative(query)

    assert advice is not None
    assert advice.endswith(f"for example avoid: {avoided}.")


@pytest.mark.parametrize(
    "query",
    [
        "not too spicy",
        "less spicy",
        "not spicy",
        "Not-so-spicy",
        "nothing too hot",
        "no spice",
        "mild",
    ],
)
def test_milder_food_points_to_max_spice(query: str) -> None:
    advice = explain_negative(query)

    assert advice is not None
    assert "max_spice" in advice
    assert "avoid" not in advice


@pytest.mark.parametrize("query", ["vegan", "vegan food", "plant-based curry"])
def test_vegan_points_to_veg_without_dairy_and_promises_nothing(query: str) -> None:
    advice = explain_negative(query)

    assert advice is not None
    assert 'veg: true with avoid: ["dairy"]' in advice
    assert "can't be guaranteed" in advice


@pytest.mark.parametrize("query", ["no meat", "without any meat", "meatless", "no non-veg"])
def test_no_meat_points_to_veg(query: str) -> None:
    assert "use veg: true" in str(explain_negative(query))


@pytest.mark.parametrize("query", ["non veg", "nonveg", "non-vegetarian", "Non Veg food"])
def test_non_veg_points_to_dish_names_and_the_profile(query: str) -> None:
    assert "no non-veg filter" in str(explain_negative(query))


@pytest.mark.parametrize("query", ["spicy", "paneer", "hot and sour", "veg thali", "north indian"])
def test_ordinary_searches_are_left_alone(query: str) -> None:
    assert explain_negative(query) is None


def test_no_real_name_looks_negative() -> None:
    names = {
        row["name"]
        for file in ("dishes.json", "restaurants.json")
        for row in read_rows(DATASET / file)
    }

    assert [name for name in names if explain_negative(name)] == []
