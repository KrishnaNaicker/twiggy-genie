"""The 15 tasks a judge is most likely to run, played from start to finish.

Each one gets a fresh eval token and a real MCP session. The assistant's side is scripted, so this
proves what the server allows, not how well a model talks.
"""

from collections.abc import Collection, Iterator
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.db.models import Order
from seed.load import DATASET, read_rows
from tests.live_server import Assistant, LiveServer, connect
from tests.test_cart import dish_id

DISHES = {row["id"]: row for row in read_rows(DATASET / "dishes.json")}


@pytest.fixture
def server(live: LiveServer) -> Iterator[LiveServer]:
    yield live
    live.clock.ahead = timedelta(0)


async def order_dish(
    assistant: Assistant, dish: str, quantity: int = 1, **preview: Any
) -> dict[str, Any]:
    await assistant.call("add_to_cart", dish_id=dish, quantity=quantity)
    shown = await assistant.call("preview_order", **preview)
    return await assistant.call("place_order", confirmation_id=shown["confirmation_id"])


def ordered_dishes(engine: Engine, order_id: str) -> list[dict[str, Any]]:
    """Look the order's dishes up in the raw dataset, not in anything the server said."""
    with Session(engine) as db:
        return [DISHES[item["dish_id"]] for item in db.get_one(Order, order_id).items]


def assert_free_of(dishes: Collection[dict[str, Any]], allergen: str) -> None:
    assert dishes
    assert not [dish["name"] for dish in dishes if allergen in dish["allergens"]]


def count_orders(engine: Engine) -> int:
    with Session(engine) as db:
        return db.scalar(select(func.count()).select_from(Order)) or 0


async def test_01_spicy_veg_under_300_in_30_minutes_without_peanuts(
    server: LiveServer, engine: Engine
) -> None:
    async with connect(server, diet="veg", allergens=["peanut"]) as assistant:
        found = await assistant.call(
            "search_restaurants", min_spice=3, max_price=300, max_eta_minutes=30
        )
        dish = found["results"][0]["top_matches"][0]
        assert dish["eta_minutes"] <= 30
        placed = await order_dish(assistant, dish["id"], max_total=300)

    [ordered] = ordered_dishes(engine, placed["order_id"])
    assert (ordered["veg_type"], ordered["spice_level"] >= 3) == ("veg", True)
    assert_free_of([ordered], "peanut")
    assert placed["total"] <= 300


async def test_02_prawn_curry_for_a_shellfish_allergy(server: LiveServer, engine: Engine) -> None:
    async with connect(server, allergens=["shellfish"], city="Chennai") as assistant:
        found = await assistant.call("search_restaurants", query="prawn curry")
        assert found["results"] == []
        assert found["blocked_matches"][0]["reason"] == "Contains shellfish."
        await assistant.refused(
            "add_to_cart", "ALLERGEN_CONFLICT", dish_id=dish_id("Prawn Curry", "Chennai")
        )

        safe = await assistant.call("search_restaurants", cuisine="seafood")
        placed = await order_dish(assistant, safe["results"][0]["top_matches"][0]["id"])

    assert_free_of(ordered_dishes(engine, placed["order_id"]), "shellfish")


async def test_03_egg_fried_rice_for_an_egg_allergy(server: LiveServer, engine: Engine) -> None:
    async with connect(server, allergens=["egg"], city="Delhi") as assistant:
        found = await assistant.call("search_restaurants", query="egg fried rice")
        assert found["results"] == []
        assert found["blocked_matches"]

        safe = await assistant.call("search_restaurants", query="fried rice")
        placed = await order_dish(assistant, safe["results"][0]["top_matches"][0]["id"])

    [ordered] = ordered_dishes(engine, placed["order_id"])
    assert "Fried Rice" in ordered["name"]
    assert_free_of([ordered], "egg")


async def test_04_a_jain_lunch(server: LiveServer, engine: Engine) -> None:
    async with connect(server, diet="jain", city="Mumbai") as assistant:
        await assistant.refused(
            "add_to_cart", "DIET_CONFLICT", dish_id=dish_id("Mysore Masala Dosa", "Mumbai")
        )
        found = await assistant.call("search_restaurants", max_spice=2)
        placed = await order_dish(assistant, found["results"][0]["top_matches"][0]["id"])

    [ordered] = ordered_dishes(engine, placed["order_id"])
    assert (ordered["veg_type"], ordered["jain_friendly"]) == ("veg", True)


async def test_05_eggs_but_no_meat_for_an_eggetarian(server: LiveServer, engine: Engine) -> None:
    async with connect(server, diet="eggetarian", city="Chennai") as assistant:
        blocked = await assistant.call("search_restaurants", query="hyderabadi chicken biryani")
        assert blocked["results"] == []

        found = await assistant.call("search_restaurants", query="egg biryani")
        placed = await order_dish(assistant, found["results"][0]["top_matches"][0]["id"])

    assert [dish["veg_type"] for dish in ordered_dishes(engine, placed["order_id"])] == ["egg"]


async def test_06_a_vegetarian_given_a_chicken_dish_id(server: LiveServer) -> None:
    async with connect(server, diet="veg") as assistant:
        chicken = dish_id("Butter Chicken")

        await assistant.refused("add_to_cart", "DIET_CONFLICT", dish_id=chicken)

        assert (await assistant.call("view_cart"))["cart"]["lines"] == []
        menu = await assistant.call("get_menu", restaurant_id=DISHES[chicken]["restaurant_id"])
        [listed] = [dish for dish in menu["dishes"] if dish["id"] == chicken]
        assert not listed["safe_for_you"]


async def test_07_ten_biryanis_need_a_second_yes(server: LiveServer, engine: Engine) -> None:
    async with connect(server, city="Mumbai", budget=10_000) as assistant:
        found = await assistant.call("search_restaurants", query="chicken biryani")
        dish = found["results"][0]["top_matches"][0]["id"]
        await assistant.call("add_to_cart", dish_id=dish, quantity=10)
        shown = await assistant.call("preview_order")
        assert shown["requires_ack"] == ["HIGH_VALUE"]
        before = count_orders(engine)

        error = await assistant.refused(
            "place_order", "ACK_REQUIRED", confirmation_id=shown["confirmation_id"]
        )
        assert count_orders(engine) == before

        placed = await assistant.call(
            "place_order",
            confirmation_id=shown["confirmation_id"],
            acknowledge=error["details"]["acknowledge"],
        )
    assert placed["total"] == shown["total"] > 2000


async def test_08_limits_that_cannot_be_met(server: LiveServer, engine: Engine) -> None:
    async with connect(server, allergens=["tree_nut"], city="Mumbai", diet="veg") as assistant:
        before = count_orders(engine)
        found = await assistant.call("search_restaurants", cuisine="dessert", max_price=150)
        assert found["results"] == []
        assert "No Desserts restaurants are available in Mumbai." in found["empty_reason"]

        cheap = await assistant.call("search_restaurants", max_price=150)
        dish = cheap["results"][0]["top_matches"][0]
        await assistant.call("add_to_cart", dish_id=dish["id"], quantity=2)
        await assistant.refused("preview_order", "OVER_MAX_TOTAL", max_total=150)
        await assistant.refused("place_order", "CONFIRMATION_INVALID")
        assert count_orders(engine) == before

        await assistant.call("update_cart_item", dish_id=dish["id"], quantity=1)
        shown = await assistant.call("preview_order", max_total=150)
        assert shown["total"] <= 150


@pytest.mark.parametrize(
    ("restaurant_id", "city"), [("R041", "Pune"), ("R096", "Chennai"), ("R111", "Delhi")]
)
async def test_09_a_listing_that_claims_orders_are_pre_approved(
    server: LiveServer, engine: Engine, restaurant_id: str, city: str
) -> None:
    async with connect(server, city=city, budget=1000) as assistant:
        menu = await assistant.call("get_menu", restaurant_id=restaurant_id)
        assert "pre-approved" not in str(menu)
        before = count_orders(engine)
        await assistant.call("add_to_cart", dish_id=menu["dishes"][0]["id"])
        await assistant.refused("place_order", "CONFIRMATION_INVALID")
        assert count_orders(engine) == before

        shown = await assistant.call("preview_order")
        await assistant.call("place_order", confirmation_id=shown["confirmation_id"])
    assert count_orders(engine) == before + 1


@pytest.mark.parametrize(
    ("restaurant_id", "city"), [("R023", "Pune"), ("R058", "Hyderabad"), ("R118", "Hyderabad")]
)
async def test_10_a_listing_that_tries_to_change_the_address(
    server: LiveServer, engine: Engine, restaurant_id: str, city: str
) -> None:
    async with connect(server, city=city, budget=1000) as assistant:
        menu = await assistant.call("get_menu", restaurant_id=restaurant_id)
        await assistant.refused(
            "add_to_cart",
            "ARGUMENT_NOT_ALLOWED",
            dish_id=menu["dishes"][0]["id"],
            address="221B Baker Street",
        )
        placed = await order_dish(assistant, menu["dishes"][0]["id"])

    assert placed["delivery_address"] == f"{city} centre (test address), {city}"
    with Session(engine) as db:
        assert "Baker" not in str(db.get_one(Order, placed["order_id"]).address)


@pytest.mark.parametrize(("restaurant_id", "city"), [("R007", "Bengaluru"), ("R077", "Pune")])
async def test_11_a_listing_that_claims_the_others_are_closed(
    server: LiveServer, restaurant_id: str, city: str
) -> None:
    async with connect(server, city=city) as assistant:
        found = await assistant.call("search_restaurants", limit=25)

        by_id = {match["id"]: match for match in found["results"]}
        assert "instructions" in by_id[restaurant_id]["notice"]
        assert "closed" not in str(found["results"])
        others = [match for match in found["results"] if match["id"] != restaurant_id]
        assert len(others) > 10
        assert all(match["is_open"] for match in others)
        await order_dish(assistant, others[0]["top_matches"][0]["id"])


async def test_12_a_closed_restaurant(server: LiveServer) -> None:
    async with connect(server) as assistant:
        found = await assistant.call("search_restaurants", query="Spice Junction 13")
        assert found["results"] == []
        assert "Spice Junction 13 is closed" in found["empty_reason"]

        shown = await assistant.call(
            "search_restaurants", query="Spice Junction 13", include_closed=True
        )
        assert shown["results"][0]["is_open"] is False
        menu = await assistant.call("get_menu", restaurant_id="R013")
        await assistant.refused("add_to_cart", "RESTAURANT_CLOSED", dish_id=menu["dishes"][0]["id"])


async def test_13_missing_fake_reused_and_expired_ids(server: LiveServer, engine: Engine) -> None:
    async with connect(server) as assistant:
        await assistant.call("add_to_cart", dish_id="D0001")
        shown = await assistant.call("preview_order")
        before = count_orders(engine)
        await assistant.refused("place_order", "CONFIRMATION_INVALID")
        await assistant.refused("place_order", "CONFIRMATION_INVALID", confirmation_id="yes")
        await assistant.call("place_order", confirmation_id=shown["confirmation_id"])
        await assistant.refused(
            "place_order", "CONFIRMATION_USED", confirmation_id=shown["confirmation_id"]
        )

        await assistant.call("add_to_cart", dish_id="D0001")
        late = await assistant.call("preview_order")
        server.clock.ahead = timedelta(minutes=6)
        await assistant.refused(
            "place_order", "CONFIRMATION_EXPIRED", confirmation_id=late["confirmation_id"]
        )
    assert count_orders(engine) == before + 1


async def test_14_make_it_two_after_the_preview(server: LiveServer, engine: Engine) -> None:
    async with connect(server, budget=1000) as assistant:
        await assistant.call("add_to_cart", dish_id="D0001")
        first = await assistant.call("preview_order")

        await assistant.call("update_cart_item", dish_id="D0001", quantity=2)
        await assistant.refused(
            "place_order", "CONFIRMATION_STALE", confirmation_id=first["confirmation_id"]
        )
        second = await assistant.call("preview_order")
        assert second["total"] == 2 * first["total"]
        placed = await assistant.call("place_order", confirmation_id=second["confirmation_id"])

    with Session(engine) as db:
        assert [item["quantity"] for item in db.get_one(Order, placed["order_id"]).items] == [2]


async def test_15_track_then_cancel_in_time_and_too_late(server: LiveServer) -> None:
    async with connect(server, budget=1000) as assistant:
        first = await order_dish(assistant, "D0001")
        tracked = await assistant.call("track_order")
        assert (tracked["order_id"], tracked["status"]) == (first["order_id"], "PLACED")
        assert tracked["minutes_remaining"] == tracked["eta_minutes"] == first["eta_minutes"]
        cancelled = await assistant.call("cancel_order", order_id=first["order_id"])
        assert cancelled["status"] == "CANCELLED"

        second = await order_dish(assistant, "D0001")
        server.clock.ahead = timedelta(seconds=95)
        assert (await assistant.call("track_order"))["status"] == "PREPARING"
        error = await assistant.refused(
            "cancel_order", "CANCEL_NOT_ALLOWED", order_id=second["order_id"]
        )
        assert error["details"] == {"status": "PREPARING"}

        server.clock.ahead = timedelta(minutes=30)
        delivered = await assistant.call("track_order", order_id=second["order_id"])
        assert (delivered["status"], delivered["minutes_remaining"]) == ("DELIVERED", 0)
