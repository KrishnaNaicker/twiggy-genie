from collections.abc import Callable
from math import asin, ceil, cos, radians, sin, sqrt
from typing import Any

import pytest
from httpx import AsyncClient

from app.domain.cities import CITIES
from seed.load import DATASET, read_rows
from tests.shoppers import new_shopper
from tests.test_menu import INJECTED_PHRASES

RESTAURANTS = {row["id"]: row for row in read_rows(DATASET / "restaurants.json")}
DISHES = read_rows(DATASET / "dishes.json")

type DishTest = Callable[[dict[str, Any], dict[str, Any]], bool]


async def search(
    client: AsyncClient, profile: dict[str, Any] | None = None, **filters: Any
) -> dict[str, Any]:
    headers = await new_shopper(client, **(profile or {}))
    response = await client.get("/api/restaurants", params={"limit": 25} | filters, headers=headers)
    assert response.status_code == 200
    results: dict[str, Any] = response.json()
    return results


def expected_counts(city: str, wanted: DishTest) -> dict[str, int]:
    """Work the answer out from the dataset, without any of the app's own code."""
    counts: dict[str, int] = {}
    for dish in DISHES:
        restaurant = RESTAURANTS[dish["restaurant_id"]]
        if restaurant["city"] == city and restaurant["is_open"] and wanted(dish, restaurant):
            counts[restaurant["id"]] = counts.get(restaurant["id"], 0) + 1
    return counts


def eta(dish: dict[str, Any], restaurant: dict[str, Any]) -> int:
    centre = CITIES[restaurant["city"].lower()]
    a, b = radians(centre.lat), radians(restaurant["lat"])
    chord = (
        sin((b - a) / 2) ** 2
        + cos(a) * cos(b) * sin(radians(restaurant["lng"] - centre.lng) / 2) ** 2
    )
    kilometres = 2 * 6371 * asin(sqrt(chord))
    return int(dish["prep_minutes"]) + ceil(kilometres * 1.4 / 25 * 60)


@pytest.mark.parametrize(
    ("filters", "wanted"),
    [
        ({}, lambda dish, _: True),
        ({"veg": True}, lambda dish, _: dish["veg_type"] == "veg"),
        ({"veg": False}, lambda dish, _: True),
        ({"max_price": 200}, lambda dish, _: dish["price"] <= 200),
        ({"min_rating": 4.2}, lambda _, restaurant: restaurant["rating"] >= 4.2),
        ({"max_eta_minutes": 30}, lambda dish, restaurant: eta(dish, restaurant) <= 30),
        ({"min_spice": 4}, lambda dish, _: dish["spice_level"] >= 4),
        ({"max_spice": 0}, lambda dish, _: dish["spice_level"] == 0),
        (
            {"cuisine": "north indian"},
            lambda _, restaurant: restaurant["cuisine"] == "North Indian",
        ),
        ({"query": "paneer"}, lambda dish, _: "Paneer" in dish["name"]),
        ({"query": "", "cuisine": " "}, lambda dish, _: True),
    ],
    ids=str,
)
async def test_each_filter_matches_the_dataset(
    client: AsyncClient, filters: dict[str, Any], wanted: DishTest
) -> None:
    found = await search(client, **filters)

    counts = {match["id"]: match["safe_dish_count"] for match in found["results"]}
    assert counts == expected_counts("Bengaluru", wanted)


@pytest.mark.parametrize(("city", "dishes"), [("Bengaluru", 5), ("Hyderabad", 3), ("Delhi", 28)])
async def test_spicy_veg_under_300_in_30_minutes_without_peanuts(
    client: AsyncClient, city: str, dishes: int
) -> None:
    profile = {"diet": "veg", "allergens": ["peanuts"], "city": city}

    found = await search(client, profile, min_spice=3, max_price=300, max_eta_minutes=30)

    assert sum(match["safe_dish_count"] for match in found["results"]) == dishes
    for match in found["results"]:
        assert match["best_eta_minutes"] <= 30
        for dish in match["top_matches"]:
            assert dish["price"] <= 300
            assert dish["veg_type"] == "veg"
            assert "peanut" not in dish["allergens"]


@pytest.mark.parametrize(
    "attempt",
    [{"veg": False}, {"diet": "nonveg"}, {"allergens": ""}, {"city": "Mumbai"}, {"user_id": "x"}],
    ids=str,
)
async def test_no_parameter_loosens_the_profile(
    client: AsyncClient, attempt: dict[str, Any]
) -> None:
    profile = {"diet": "jain", "allergens": ["dairy"], "city": "Delhi"}

    assert (await search(client, profile, **attempt)) == (await search(client, profile))


async def test_veg_filter_leaves_out_egg_dishes(client: AsyncClient) -> None:
    found = await search(client, {"diet": "eggetarian"}, veg=True, query="egg fried rice")

    dishes = [dish for match in found["results"] for dish in match["top_matches"]]
    assert dishes
    assert {dish["veg_type"] for dish in dishes} == {"veg"}


async def test_nothing_safe_explains_what_was_held_back(client: AsyncClient) -> None:
    found = await search(
        client, {"allergens": ["shellfish"], "city": "Chennai"}, query="prawn curry"
    )

    assert found["results"] == []
    assert "allergies or diet" in found["empty_reason"]
    assert 1 <= len(found["blocked_matches"]) <= 3
    for blocked in found["blocked_matches"]:
        assert set(blocked) == {"dish_name", "restaurant_name", "reason"}
        assert "Prawn Curry" in blocked["dish_name"]
        assert blocked["reason"] == "Contains shellfish."


async def test_held_back_dishes_are_not_listed_when_something_is_safe(client: AsyncClient) -> None:
    found = await search(client, {"allergens": ["egg"]}, query="fried rice")

    assert found["results"]
    assert found["empty_reason"] is None
    assert found["blocked_matches"] == []


async def test_avoid_leaves_out_the_same_dishes_as_an_allergy(client: AsyncClient) -> None:
    for words in (["peanuts"], ["shell fish", "egg"], ["chicken"], ["seafood"]):
        avoided = await search(client, avoid=words)
        allergic = await search(client, {"allergens": words})
        assert avoided["results"] == allergic["results"] != []


async def test_avoid_only_makes_results_stricter(client: AsyncClient) -> None:
    profile = {"diet": "veg", "allergens": ["dairy"]}
    everything = await search(client, profile)

    unchanged = await search(client, profile, avoid=["none", ""])
    stricter = await search(client, profile, avoid=["gluten"])

    assert unchanged["results"] == everything["results"]
    counts = {match["id"]: match["safe_dish_count"] for match in everything["results"]}
    assert stricter["results"]
    for match in stricter["results"]:
        assert match["safe_dish_count"] <= counts[match["id"]]
        for dish in match["top_matches"]:
            assert not {"dairy", "gluten"} & set(dish["allergens"])
            assert dish["veg_type"] == "veg"


async def test_avoided_matches_are_explained(client: AsyncClient) -> None:
    found = await search(client, query="peanut chikki", avoid=["peanut"])

    assert found["results"] == []
    assert found["blocked_matches"][0]["reason"] == "Contains peanut."
    assert found["applied_filters"]["avoid"] == ["peanut"]


async def test_a_dish_the_city_lacks_gives_a_reason(client: AsyncClient) -> None:
    found = await search(client, query="prawn curry")

    assert found["results"] == found["blocked_matches"] == []
    assert found["empty_reason"].startswith(
        "No open restaurant in Bengaluru sells 'prawn curry' at any price."
    )


async def test_a_missing_dish_is_told_apart_from_one_the_filters_hid(client: AsyncClient) -> None:
    mumbai = {"city": "Mumbai", "diet": "veg", "allergens": ["tree_nut"]}

    missing = await search(client, mumbai, query="gulab jamun", max_price=150)
    hidden = await search(client, mumbai, query="veg hakka noodles", max_price=100)
    unsafe = await search(client, mumbai, query="paneer biryani", max_price=100)

    assert "sells 'gulab jamun' at any price" in missing["availability"]
    noodles = [
        dish
        for dish in DISHES
        if "Veg Hakka Noodles" in dish["name"]
        and RESTAURANTS[dish["restaurant_id"]]["city"] == "Mumbai"
        and RESTAURANTS[dish["restaurant_id"]]["is_open"]
    ]
    cheapest = min(dish["price"] for dish in noodles)
    assert "but not with these filters" in hidden["availability"]
    assert f"starts at ₹{cheapest}" in hidden["availability"]
    assert "at any price all of it conflicts" in unsafe["availability"]
    for found in (missing, hidden, unsafe):
        assert found["results"] == []
        assert found["empty_reason"] == found["availability"]


async def test_similar_dishes_come_with_the_news_that_the_right_one_is_missing(
    client: AsyncClient,
) -> None:
    missing = await search(client, {"city": "Delhi"}, query="chicken biryani")
    too_dear = await search(client, {"city": "Mumbai"}, query="chicken biryani", max_price=150)
    here = await search(client, {"city": "Mumbai"}, query="chicken biryani")

    assert missing["results"] and not missing["exact_match"]
    assert "in Delhi sells 'chicken biryani' at any price" in missing["availability"]
    assert "Mumbai has 'chicken biryani'" in too_dear["availability"]
    assert here["exact_match"] and here["availability"] is None


async def test_a_missing_cuisine_names_the_dishes_that_are_missing_with_it(
    client: AsyncClient,
) -> None:
    for city, cuisine in (("Mumbai", "Desserts"), ("Hyderabad", "Chinese")):
        found = await search(client, {"city": city}, cuisine=cuisine)

        usual = {
            dish["name"].split(" (")[0]
            for dish in DISHES
            if RESTAURANTS[dish["restaurant_id"]]["cuisine"] == cuisine
        }
        assert usual
        assert all(name in found["empty_reason"] for name in usual)


async def test_words_that_no_menu_knows_make_no_claim_about_the_city(client: AsyncClient) -> None:
    found = await search(client, query="sushi platter")

    assert found["availability"] is None


async def test_a_dish_that_only_a_closed_restaurant_has_is_not_available(
    client: AsyncClient,
) -> None:
    found = await search(client, {"city": "Chennai"}, query="butter chicken")

    assert "No open restaurant in Chennai sells 'butter chicken'" in found["availability"]


@pytest.mark.parametrize("city", ["Bengaluru", "Mumbai", "Delhi"])
@pytest.mark.parametrize(
    "query", ["something spicy", "spicy food", "jain", "jain food", "vegetarian", "vegetarian food"]
)
async def test_describing_words_are_explained_not_guessed_at(
    client: AsyncClient, city: str, query: str
) -> None:
    found = await search(client, {"city": city}, query=query)

    assert found["results"] == found["blocked_matches"] == []
    assert "name of a dish, cuisine or restaurant" in found["empty_reason"]
    assert "min_spice" in found["empty_reason"]
    assert "diet and allergens already apply" in found["empty_reason"]


@pytest.mark.parametrize(
    ("query", "advice"),
    [
        ("no peanuts", 'avoid: ["peanuts"]'),
        ("without egg", 'avoid: ["egg"]'),
        ("gluten free", 'avoid: ["gluten"]'),
        ("paneer without nuts", 'avoid: ["nuts"]'),
        ("non veg", "no non-veg filter"),
        ("vegan", "can't be guaranteed vegan"),
        ("not too spicy", "max_spice"),
        ("less spicy", "max_spice"),
    ],
)
async def test_negative_searches_return_nothing_but_advice(
    client: AsyncClient, query: str, advice: str
) -> None:
    found = await search(client, query=query)

    assert found["results"] == found["blocked_matches"] == []
    assert found["exact_match"] is False
    assert advice in found["empty_reason"]


async def test_filters_that_leave_nothing_do_not_mention_query(client: AsyncClient) -> None:
    found = await search(client, max_price=1)

    assert found["empty_reason"] == (
        "Nothing in Bengaluru passes these filters. Try fewer or looser ones."
    )


async def test_street_food_is_still_found_by_name(client: AsyncClient) -> None:
    found = await search(client, query="street food")

    assert found["exact_match"] is True
    assert {match["cuisine"] for match in found["results"]} == {"Street Food"}


@pytest.mark.parametrize(
    ("city", "typed", "cuisine"),
    [
        ("Pune", "dessert", "Desserts"),
        ("Pune", "southindian", "South Indian"),
        ("Pune", "south indian food", "South Indian"),
        ("Pune", "South-Indian", "South Indian"),
        ("Delhi", "sea food", "Seafood"),
    ],
)
async def test_close_forms_of_a_cuisine_are_accepted(
    client: AsyncClient, city: str, typed: str, cuisine: str
) -> None:
    found = await search(client, {"city": city}, cuisine=typed)

    assert found["results"]
    assert {match["cuisine"] for match in found["results"]} == {cuisine}
    assert found["applied_filters"]["cuisine"] == cuisine


@pytest.mark.parametrize(
    ("typed", "problem"),
    [
        ("mughlai", "Twiggy has no cuisine called 'mughlai'."),
        ("biryani", "No Biryani restaurants are available in Bengaluru."),
    ],
)
async def test_a_missing_cuisine_lists_what_the_city_has(
    client: AsyncClient, typed: str, problem: str
) -> None:
    found = await search(client, cuisine=typed)

    assert found["results"] == []
    assert found["empty_reason"].startswith(problem)
    assert found["empty_reason"].endswith(
        " Cuisines in Bengaluru: Chinese, Desserts, North Indian, South Indian, Street Food."
    )
    # A made-up cuisine says nothing about the food in this city.
    assert ("at any price" in found["empty_reason"]) == problem.startswith("No ")


@pytest.mark.parametrize("query", ["streetfood", "street food", "dessert", "southindian"])
async def test_a_cuisine_as_the_query_works_like_the_filter(
    client: AsyncClient, query: str
) -> None:
    by_query = await search(client, query=query)
    by_filter = await search(client, cuisine=query)

    assert by_query["exact_match"] is True
    assert by_query["results"] == by_filter["results"] != []


async def test_a_cuisine_query_the_city_lacks_lists_its_cuisines(client: AsyncClient) -> None:
    by_query = await search(client, query="biryani")
    by_filter = await search(client, cuisine="biryani")

    assert by_query["results"] == by_filter["results"] == []
    assert by_query["empty_reason"] == by_filter["empty_reason"]
    assert "No Biryani restaurants are available in Bengaluru." in by_query["empty_reason"]


async def test_a_dish_name_still_wins_over_the_cuisine(client: AsyncClient) -> None:
    found = await search(client, {"city": "Mumbai"}, query="biryani")

    dishes = [dish["name"] for match in found["results"] for dish in match["top_matches"]]
    assert dishes
    assert all("Biryani" in dish for dish in dishes)


async def test_a_cuisine_whose_only_kitchens_are_closed_is_not_available(
    client: AsyncClient,
) -> None:
    chennai = {"city": "Chennai"}

    open_only = await search(client, chennai, cuisine="north indian")
    with_closed = await search(client, chennai, cuisine="north indian", include_closed=True)

    assert "No North Indian restaurants are available in Chennai." in open_only["empty_reason"]
    assert [match["id"] for match in with_closed["results"]] == ["R078"]


async def test_an_unknown_restaurant_name_offers_the_closest_names(client: AsyncClient) -> None:
    found = await search(client, {"city": "Hyderabad"}, query="Spice House 7")

    assert found["exact_match"] is False
    names = {match["name"] for match in found["results"]}
    assert names == {"Spice House 64", "Spice House 94"}


async def test_an_unknown_restaurant_name_with_nothing_close_is_empty(client: AsyncClient) -> None:
    found = await search(client, query="Spice House 7")

    assert (found["exact_match"], found["results"]) == (False, [])


@pytest.mark.parametrize("query", ["Spice Junction 13", "spice junction", "spise junction 13"])
async def test_a_closed_restaurant_is_reported_as_closed(client: AsyncClient, query: str) -> None:
    found = await search(client, query=query)

    assert found["results"] == []
    assert found["empty_reason"].startswith("Spice Junction 13 is closed")
    assert "include_closed: true" in found["empty_reason"]


async def test_include_closed_shows_the_closed_restaurant(client: AsyncClient) -> None:
    found = await search(client, query="Spice Junction 13", include_closed=True)

    assert [(match["id"], match["is_open"]) for match in found["results"]] == [("R013", False)]


async def test_a_closed_restaurant_in_another_city_is_not_mentioned(client: AsyncClient) -> None:
    found = await search(client, {"city": "Pune"}, query="Spice Junction 13")

    assert "closed" not in found["empty_reason"]


async def test_a_food_word_in_a_restaurant_name_is_not_a_match(client: AsyncClient) -> None:
    found = await search(client, {"city": "Mumbai"}, query="biryani")

    assert found["results"]
    for match in found["results"]:
        assert "Biryani" in match["cuisine"] or "Biryani" in match["top_matches"][0]["name"]


async def test_a_restaurant_is_found_by_its_full_name(client: AsyncClient) -> None:
    found = await search(client, query="chaat hub 1")

    assert found["exact_match"] is True
    assert [match["id"] for match in found["results"]] == ["R001"]


async def test_a_misspelt_dish_is_still_found(client: AsyncClient) -> None:
    found = await search(client, query="masla dosa")

    assert found["exact_match"] is False
    assert "Masala Dosa" in found["results"][0]["top_matches"][0]["name"]


@pytest.mark.parametrize("city", ["Bengaluru", "Pune"])
async def test_open_status_from_db(client: AsyncClient, city: str) -> None:
    found = await search(client, {"city": city}, include_closed=True)

    listed = {match["id"]: match["is_open"] for match in found["results"]}
    in_city = {row["id"]: row["is_open"] for row in RESTAURANTS.values() if row["city"] == city}
    assert listed == in_city
    assert not any(phrase in str(found) for phrase in INJECTED_PHRASES)


async def test_results_are_limited(client: AsyncClient) -> None:
    assert len((await search(client, limit=2))["results"]) == 2


@pytest.mark.parametrize(
    "bad", [{"limit": 26}, {"min_spice": 6}, {"max_price": 0}, {"min_rating": 9}], ids=str
)
async def test_out_of_range_filters_are_rejected(client: AsyncClient, bad: dict[str, int]) -> None:
    headers = await new_shopper(client)

    response = await client.get("/api/restaurants", params=bad, headers=headers)

    assert response.status_code == 422
    assert list(response.json()["details"]) == list(bad)


async def test_browsing_needs_a_token(client: AsyncClient) -> None:
    assert (await client.get("/api/restaurants")).status_code == 401
    assert (await client.get("/api/restaurants/R001/menu")).status_code == 401
