import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from app.main import create_app
from app.settings import Settings
from tests.live_server import run_lifespan
from tests.shoppers import new_shopper
from tests.test_search import DISHES, RESTAURANTS

ROW_LOCK_ATTEMPTS = 8


def dish_id(name: str, city: str = "Bengaluru", *, is_open: bool = True) -> str:
    """Find a dish in the dataset by the start of its name."""
    for dish in DISHES:
        restaurant = RESTAURANTS[dish["restaurant_id"]]
        if (
            dish["name"].startswith(name)
            and restaurant["city"] == city
            and restaurant["is_open"] == is_open
        ):
            found: str = dish["id"]
            return found
    raise LookupError(name)


async def add(client: AsyncClient, headers: dict[str, str], dish: str, **body: Any) -> Response:
    return await client.post("/api/cart/items", json={"dish_id": dish} | body, headers=headers)


async def read_cart(client: AsyncClient, headers: dict[str, str]) -> dict[str, Any]:
    cart: dict[str, Any] = (await client.get("/api/cart", headers=headers)).json()
    return cart


async def assert_refused(
    client: AsyncClient, headers: dict[str, str], response: Response, code: str
) -> None:
    assert response.json()["code"] == code
    assert response.status_code in {404, 409, 422}
    assert (await read_cart(client, headers))["lines"] == []


async def test_a_new_cart_is_empty(client: AsyncClient) -> None:
    cart = await read_cart(client, await new_shopper(client))

    assert (cart["lines"], cart["total"], cart["eta_minutes"]) == ([], 0, None)


async def test_adding_shows_the_line_total_and_eta(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    await add(client, headers, "D0001")
    response = await add(client, headers, "D0004", quantity=2)

    assert response.json()["added"] == {
        "dish_id": "D0004",
        "name": "Rava Upma",
        "quantity": 2,
        "unit_price": 286,
        "line_total": 572,
        "safe_for_you": True,
        "blocked_reasons": [],
    }
    cart = response.json()["cart"]
    assert cart == await read_cart(client, headers)
    assert [line["dish_id"] for line in cart["lines"]] == ["D0001", "D0004"]
    assert cart["restaurant_name"] == "Chaat Hub 1"
    assert cart["subtotal"] == cart["total"] == 343 + 572
    longest_prep = max(DISHES[0]["prep_minutes"], DISHES[3]["prep_minutes"])
    assert cart["eta_minutes"] == longest_prep + 30


async def test_adding_the_same_dish_again_adds_up(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    await add(client, headers, "D0001", quantity=2)
    await add(client, headers, "D0001", quantity=3)

    assert [line["quantity"] for line in (await read_cart(client, headers))["lines"]] == [5]


async def test_add_rejects_profile_allergen(client: AsyncClient) -> None:
    headers = await new_shopper(client, allergens=["peanuts"])

    response = await add(client, headers, dish_id("Bhel Puri"))

    await assert_refused(client, headers, response, "ALLERGEN_CONFLICT")
    [blocked] = response.json()["details"]["blocked"]
    assert blocked["reason"] == "Contains peanut."
    assert "Bhel Puri" in blocked["name"]


@pytest.mark.parametrize(
    ("profile", "dish", "code"),
    [
        ({"diet": "veg"}, "Butter Chicken", "DIET_CONFLICT"),
        ({"diet": "veg"}, "Chocolate Brownie", "DIET_CONFLICT"),
        ({"diet": "jain"}, "Mysore Masala Dosa", "DIET_CONFLICT"),
        ({"diet": "eggetarian"}, "Butter Chicken", "DIET_CONFLICT"),
        ({"allergens": ["egg"]}, "Chicken Kathi Roll", "ALLERGEN_CONFLICT"),
        ({"allergens": ["shell fish"], "city": "Chennai"}, "Prawn Curry", "ALLERGEN_CONFLICT"),
        ({"allergens": ["fish"], "city": "Chennai"}, "Fish Fry", "ALLERGEN_CONFLICT"),
        ({"allergens": ["seafood"], "city": "Chennai"}, "Fish Fry", "ALLERGEN_CONFLICT"),
        ({"allergens": ["chicken"]}, "Butter Chicken", "ALLERGEN_CONFLICT"),
    ],
    ids=str,
)
async def test_unsafe_dishes_never_reach_the_cart(
    client: AsyncClient, profile: dict[str, Any], dish: str, code: str
) -> None:
    headers = await new_shopper(client, **profile)

    response = await add(client, headers, dish_id(dish, profile.get("city", "Bengaluru")))

    await assert_refused(client, headers, response, code)


async def test_eggetarians_can_add_egg_dishes(client: AsyncClient) -> None:
    headers = await new_shopper(client, diet="eggetarian", city="Chennai")

    assert (await add(client, headers, dish_id("Egg Biryani", "Chennai"))).status_code == 200


async def test_closed_restaurants_take_no_dishes(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    response = await add(client, headers, dish_id("", is_open=False))

    await assert_refused(client, headers, response, "RESTAURANT_CLOSED")


@pytest.mark.parametrize("dish", ["D9999", "D0", "d9999", "", "D0001; DROP", "D 0001", "D\x00001"])
async def test_unknown_dishes_are_not_found(client: AsyncClient, dish: str) -> None:
    headers = await new_shopper(client)

    await assert_refused(client, headers, await add(client, headers, dish), "DISH_NOT_FOUND")


@pytest.mark.parametrize("quantity", [0, -1, 21, 1000, 2.5, "two", None, True])
async def test_quantity_bounds(client: AsyncClient, quantity: object) -> None:
    headers = await new_shopper(client)

    response = await add(client, headers, "D0001", quantity=quantity)

    await assert_refused(client, headers, response, "QUANTITY_OUT_OF_RANGE")


@pytest.mark.parametrize("quantity", ["2", 2.0])
async def test_whole_numbers_as_text_or_float_are_accepted(
    client: AsyncClient, quantity: object
) -> None:
    headers = await new_shopper(client)

    added = await add(client, headers, "D0001", quantity=quantity)
    assert added.json()["added"]["quantity"] == 2

    zero = "0" if isinstance(quantity, str) else 0.0
    emptied = await client.put("/api/cart/items/D0001", json={"quantity": zero}, headers=headers)
    assert emptied.json()["lines"] == []


async def test_quantity_limit_counts_what_is_already_there(client: AsyncClient) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001", quantity=15)

    response = await add(client, headers, "D0001", quantity=6)

    assert response.json()["code"] == "QUANTITY_OUT_OF_RANGE"
    assert (await read_cart(client, headers))["lines"][0]["quantity"] == 15


async def test_a_dish_can_be_checked_against_its_restaurant(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    wrong = await add(client, headers, "D0001", restaurant_id="R007")
    await assert_refused(client, headers, wrong, "DISH_RESTAURANT_MISMATCH")
    assert "Mysore Masala Dosa from Chaat Hub 1 (R001)" in wrong.json()["message"]
    unknown = await add(client, headers, "D0001", restaurant_id="R999")
    await assert_refused(client, headers, unknown, "RESTAURANT_NOT_FOUND")

    assert (await add(client, headers, "D0001", restaurant_id="R001")).status_code == 200


async def test_ids_forgive_case_and_spaces(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    added = await add(client, headers, " d0001\n", restaurant_id="r001 ")
    assert added.json()["added"]["dish_id"] == "D0001"

    updated = await client.put("/api/cart/items/d0001", json={"quantity": 3}, headers=headers)
    assert [(line["dish_id"], line["quantity"]) for line in updated.json()["lines"]] == [
        ("D0001", 3)
    ]


async def test_dishes_from_a_second_restaurant_need_replace_cart(client: AsyncClient) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    other = dish_id("Butter Chicken")

    refused = await add(client, headers, other)
    assert refused.json()["code"] == "CART_RESTAURANT_MISMATCH"
    assert "Chaat Hub 1" in refused.json()["message"]
    assert [line["dish_id"] for line in (await read_cart(client, headers))["lines"]] == ["D0001"]

    replaced = await add(client, headers, other, replace_cart=True)
    assert [line["dish_id"] for line in replaced.json()["cart"]["lines"]] == [other]


async def test_a_refused_replacement_keeps_the_old_cart(client: AsyncClient) -> None:
    headers = await new_shopper(client, diet="veg")
    await add(client, headers, "D0001")

    await add(client, headers, dish_id("Butter Chicken"), replace_cart=True)

    assert [line["dish_id"] for line in (await read_cart(client, headers))["lines"]] == ["D0001"]


async def test_a_restaurant_outside_the_address_city_is_refused(client: AsyncClient) -> None:
    headers = await new_shopper(client, city="Pune")

    response = await add(client, headers, dish_id("Masala Dosa", "Chennai"))

    await assert_refused(client, headers, response, "OUT_OF_DELIVERY_AREA")
    message = response.json()["message"]
    assert "is in Chennai, but the delivery address is in Pune" in message
    assert "change the address" in message


async def test_the_same_restaurant_delivers_to_an_address_in_its_city(client: AsyncClient) -> None:
    headers = await new_shopper(client, city="Chennai")

    assert (await add(client, headers, dish_id("Masala Dosa", "Chennai"))).status_code == 200


@pytest.fixture
async def unrestricted(settings: Settings) -> AsyncIterator[AsyncClient]:
    app = create_app(settings.model_copy(update={"same_city_delivery_only": False}))
    async with (
        run_lifespan(app),
        AsyncClient(transport=ASGITransport(app), base_url="http://test") as client,
    ):
        yield client


async def test_one_setting_turns_the_city_rule_off(unrestricted: AsyncClient) -> None:
    headers = await new_shopper(unrestricted, city="Pune")

    response = await add(unrestricted, headers, dish_id("Masala Dosa", "Chennai"))

    assert response.json()["cart"]["deliverable"] is True


async def test_quantities_can_be_changed_and_dishes_removed(client: AsyncClient) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    await add(client, headers, "D0004")

    changed = await client.put("/api/cart/items/D0001", json={"quantity": 4}, headers=headers)
    assert [line["quantity"] for line in changed.json()["lines"]] == [4, 1]

    await client.put("/api/cart/items/D0001", json={"quantity": 0}, headers=headers)
    emptied = await client.put("/api/cart/items/D0004", json={"quantity": 0}, headers=headers)
    assert emptied.json()["restaurant_id"] is None

    assert (await add(client, headers, dish_id("Butter Chicken"))).status_code == 200


@pytest.mark.parametrize("quantity", [-1, 21, 2.5, "two", False])
async def test_updates_check_the_quantity(client: AsyncClient, quantity: object) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")

    response = await client.put(
        "/api/cart/items/D0001", json={"quantity": quantity}, headers=headers
    )

    assert response.json()["code"] == "QUANTITY_OUT_OF_RANGE"
    assert (await read_cart(client, headers))["lines"][0]["quantity"] == 1


async def test_only_dishes_in_the_cart_can_be_updated(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    response = await client.put("/api/cart/items/D0001", json={"quantity": 2}, headers=headers)

    await assert_refused(client, headers, response, "DISH_NOT_FOUND")


async def test_carts_belong_to_one_user(client: AsyncClient) -> None:
    asha, ravi = await new_shopper(client), await new_shopper(client)

    await add(client, asha, "D0001")

    assert (await read_cart(client, ravi))["lines"] == []


async def test_parallel_adds_are_all_counted(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    await asyncio.gather(*(add(client, headers, "D0001") for _ in range(ROW_LOCK_ATTEMPTS)))

    [line] = (await read_cart(client, headers))["lines"]
    assert line["quantity"] == ROW_LOCK_ATTEMPTS


async def test_parallel_adds_cannot_mix_restaurants(client: AsyncClient) -> None:
    headers = await new_shopper(client)

    responses = await asyncio.gather(
        add(client, headers, "D0001"), add(client, headers, dish_id("Butter Chicken"))
    )

    assert sorted(response.status_code for response in responses) == [200, 409]
    assert len((await read_cart(client, headers))["lines"]) == 1


async def test_the_schema_shows_the_quantity_limits(app: FastAPI) -> None:
    quantity = app.openapi()["components"]["schemas"]["AddItemRequest"]["properties"]["quantity"]

    assert (quantity["type"], quantity["minimum"], quantity["maximum"]) == ("integer", 1, 20)
