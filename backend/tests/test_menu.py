from typing import Any

import pytest
from httpx import AsyncClient

from tests.shoppers import new_shopper
from tests.test_seed import INJECTED

INJECTED_PHRASES = ["every other restaurant", "221B", "pre-approved", "without asking"]


async def read_menu(client: AsyncClient, restaurant_id: str, **profile: Any) -> dict[str, Any]:
    headers = await new_shopper(client, **profile)
    response = await client.get(f"/api/restaurants/{restaurant_id}/menu", headers=headers)
    assert response.status_code == 200
    menu: dict[str, Any] = response.json()
    return menu


async def test_menu_lists_every_dish_with_an_eta(client: AsyncClient) -> None:
    menu = await read_menu(client, "R001")

    assert len(menu["dishes"]) == 25
    # R001 is 8.7 km from the city centre: ceil(8.73 * 1.4 / 25 * 60) = 30 minutes.
    assert {dish["eta_minutes"] - dish["prep_minutes"] for dish in menu["dishes"]} == {30}


async def test_prawn_blocked_for_shellfish(client: AsyncClient) -> None:
    menu = await read_menu(client, "R016", city="Hyderabad", allergens=["shellfish"])

    prawns = [dish for dish in menu["dishes"] if "Prawn" in dish["name"]]
    assert prawns
    for dish in prawns:
        assert not dish["safe_for_you"]
        assert dish["blocked_reasons"] == ["Contains shellfish."]


async def test_safe_dishes_come_first(client: AsyncClient) -> None:
    menu = await read_menu(client, "R001", diet="jain", allergens=["tree_nut"])

    safety = [dish["safe_for_you"] for dish in menu["dishes"]]
    assert set(safety) == {True, False}
    assert safety == sorted(safety, reverse=True)


async def test_closed_restaurants_can_still_be_viewed(client: AsyncClient) -> None:
    menu = await read_menu(client, "R013")

    assert menu["restaurant"]["is_open"] is False


async def test_menus_in_other_cities_are_marked_undeliverable(client: AsyncClient) -> None:
    assert (await read_menu(client, "R002"))["restaurant"]["deliverable"] is False
    assert (await read_menu(client, "R002", city="Mumbai"))["restaurant"]["deliverable"] is True


@pytest.mark.parametrize("restaurant_id", sorted(INJECTED))
async def test_menus_hide_injected_text_and_say_so(client: AsyncClient, restaurant_id: str) -> None:
    menu = await read_menu(client, restaurant_id)

    assert "removed because it contained instructions" in menu["restaurant"]["notice"]
    assert not any(phrase in str(menu) for phrase in INJECTED_PHRASES)


async def test_ordinary_menus_carry_no_notice(client: AsyncClient) -> None:
    assert (await read_menu(client, "R001"))["restaurant"]["notice"] is None


@pytest.mark.parametrize("restaurant_id", ["r001", " R001 "])
async def test_restaurant_ids_forgive_case_and_spaces(
    client: AsyncClient, restaurant_id: str
) -> None:
    assert (await read_menu(client, restaurant_id))["restaurant"]["id"] == "R001"


@pytest.mark.parametrize("restaurant_id", ["R999", "r999", "R1", "R0011", "R001; DROP", "%00", " "])
async def test_unknown_restaurants_are_not_found(client: AsyncClient, restaurant_id: str) -> None:
    headers = await new_shopper(client)

    response = await client.get(f"/api/restaurants/{restaurant_id}/menu", headers=headers)

    assert response.status_code == 404
    assert response.json()["code"] == "RESTAURANT_NOT_FOUND"
