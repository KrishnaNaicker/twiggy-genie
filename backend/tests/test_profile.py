from typing import Any

import pytest
from httpx import AsyncClient, Response

from tests.shoppers import new_shopper
from tests.test_cart import add, dish_id, read_cart

NEW_ADDRESS = "4 Mount Road"


async def change(client: AsyncClient, headers: dict[str, str], **fields: Any) -> Response:
    return await client.patch("/api/me", json=fields, headers=headers)


async def read_profile(client: AsyncClient, headers: dict[str, str]) -> dict[str, Any]:
    profile: dict[str, Any] = (await client.get("/api/me", headers=headers)).json()
    return profile


@pytest.mark.parametrize(
    ("field", "value", "stored"),
    [
        ("name", "Ravi", "Ravi"),
        ("diet", "jain", "jain"),
        ("allergens", ["Peanuts", "kiwi"], ["peanut", "kiwi"]),
        ("allergens", [], []),
        ("budget", 900, 900),
        ("address", NEW_ADDRESS, NEW_ADDRESS),
    ],
)
async def test_one_field_changes_and_the_rest_stay(
    client: AsyncClient, field: str, value: Any, stored: Any
) -> None:
    headers = await new_shopper(client, allergens=["egg"])
    before = await read_profile(client, headers)

    response = await change(client, headers, **{field: value})

    assert response.json() == before | {field: stored}
    assert await read_profile(client, headers) == before | {field: stored}


async def test_hindi_allergens_are_read_or_refused(client: AsyncClient) -> None:
    headers = await new_shopper(client, allergens=["egg"])

    saved = await change(client, headers, allergens=["मूंगफली", "तिल", "दूध"])
    assert saved.json()["allergens"] == ["dairy", "peanut", "sesame"]

    refused = await change(client, headers, allergens=["peanut", "सिंघाड़ा"])
    assert refused.status_code == 422
    assert refused.json()["details"] == {
        "allergens.1": "I can't read सिंघाड़ा. Please write it in English."
    }
    assert (await read_profile(client, headers))["allergens"] == ["dairy", "peanut", "sesame"]


async def test_signing_up_reads_hindi_allergens_too(client: AsyncClient) -> None:
    account = {
        "email": "hindi@example.com",
        "password": "correct horse",
        "name": "Asha",
        "address": NEW_ADDRESS,
        "diet": "veg",
        "city": "Delhi",
    }
    refused = await client.post("/api/auth/signup", json=account | {"allergens": ["सिंघाड़ा"]})
    assert refused.status_code == 422

    made = await client.post("/api/auth/signup", json=account | {"allergens": ["मूंगफली"]})
    headers = {"Authorization": f"Bearer {made.json()['token']}"}
    assert (await read_profile(client, headers))["allergens"] == ["peanut"]


async def test_a_new_allergen_applies_to_the_next_dish(client: AsyncClient) -> None:
    headers = await new_shopper(client)
    bhel_puri = dish_id("Bhel Puri")
    assert (await add(client, headers, bhel_puri)).status_code == 200

    await change(client, headers, allergens=["peanut"])

    assert (await add(client, headers, bhel_puri)).json()["code"] == "ALLERGEN_CONFLICT"


async def test_a_dish_that_became_unsafe_stays_in_the_cart_and_is_flagged(
    client: AsyncClient,
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    await add(client, headers, "D0002")

    await change(client, headers, diet="veg", allergens=["masala"])

    lines = (await read_cart(client, headers))["lines"]
    assert [(line["name"], line["safe_for_you"]) for line in lines] == [
        ("Mysore Masala Dosa", False),
        ("Chettinad Chicken", False),
    ]
    assert lines[0]["blocked_reasons"] == ["The name suggests it may contain masala."]
    assert lines[1]["blocked_reasons"] == ["It's non-vegetarian, which doesn't fit a veg diet."]


async def test_changing_city_needs_a_new_address(client: AsyncClient) -> None:
    headers = await new_shopper(client, city="Pune")

    response = await change(client, headers, city="Chennai")

    assert (response.status_code, response.json()["code"]) == (422, "ADDRESS_REQUIRED")
    assert (await read_profile(client, headers))["city"] == "Pune"


async def test_sending_the_same_city_needs_no_address(client: AsyncClient) -> None:
    headers = await new_shopper(client, city="Bangalore")

    assert (await change(client, headers, city="Bengaluru")).status_code == 200


async def test_a_new_address_opens_that_citys_restaurants(client: AsyncClient) -> None:
    headers = await new_shopper(client, city="Pune")
    dosa = dish_id("Masala Dosa", "Chennai")
    assert (await add(client, headers, dosa)).json()["code"] == "OUT_OF_DELIVERY_AREA"

    await change(client, headers, city="Madras", address=NEW_ADDRESS)

    cart = (await add(client, headers, dosa)).json()["cart"]
    assert cart["deliverable"] is True
    assert cart["eta_minutes"] < 90


async def test_a_cart_from_the_old_city_is_kept_and_flagged(client: AsyncClient) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001", quantity=2)

    await change(client, headers, city="Chennai", address=NEW_ADDRESS)

    cart = await read_cart(client, headers)
    assert [(line["dish_id"], line["quantity"]) for line in cart["lines"]] == [("D0001", 2)]
    assert cart["deliverable"] is False
    assert "is in Bengaluru, but the delivery address is in Chennai" in cart["delivery_problem"]
    assert cart["eta_minutes"] is None

    more = await client.put("/api/cart/items/D0001", json={"quantity": 3}, headers=headers)
    assert more.json()["code"] == "OUT_OF_DELIVERY_AREA"
    removed = await client.put("/api/cart/items/D0001", json={"quantity": 0}, headers=headers)
    assert removed.json()["lines"] == []


async def test_moving_back_makes_the_cart_deliverable_again(client: AsyncClient) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    await change(client, headers, city="Chennai", address=NEW_ADDRESS)

    await change(client, headers, city="Bengaluru", address="12 MG Road")

    assert (await read_cart(client, headers))["deliverable"] is True


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("diet", "vegan"),
        ("diet", None),
        ("allergens", None),
        ("city", "Gurgaon"),
        ("budget", 0),
        ("address", " "),
        ("email", "new@example.com"),
        ("password", "a new password"),
        ("is_eval", False),
    ],
)
async def test_invalid_changes_are_refused(client: AsyncClient, field: str, value: Any) -> None:
    headers = await new_shopper(client)
    before = await read_profile(client, headers)

    response = await change(client, headers, **{"name": "Changed", field: value})

    assert response.status_code == 422
    assert list(response.json()["details"]) == [field]
    assert await read_profile(client, headers) == before


async def test_changing_a_profile_needs_a_token(client: AsyncClient) -> None:
    assert (await change(client, {}, name="Ravi")).status_code == 401
