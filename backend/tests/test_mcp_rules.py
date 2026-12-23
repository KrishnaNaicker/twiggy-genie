"""The rules an assistant can run into, each tried through a real MCP client session."""

import asyncio
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from mcp.types import TextContent
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.db.models import Dish, Order, Restaurant
from seed.load import DATASET, read_rows
from tests.live_server import Assistant, LiveServer, connect
from tests.test_cart import dish_id
from tests.test_place_order import ChangeCatalogue
from tests.test_seed import INJECTED

DOSA = "D0001"
UPMA = "D0004"


def count_orders(engine: Engine) -> int:
    with Session(engine) as db:
        return db.scalar(select(func.count()).select_from(Order)) or 0


async def preview_dish(assistant: Assistant, dish: str = DOSA, quantity: int = 1) -> dict[str, Any]:
    await assistant.call("add_to_cart", dish_id=dish, quantity=quantity)
    return await assistant.call("preview_order")


# Diet and allergens


async def test_no_profile_mutation_tool(live: LiveServer) -> None:
    async with connect(live, allergens=["peanut"], city="Delhi") as assistant:
        chikki = dish_id("Peanut Chikki", "Delhi")
        before = await assistant.call("get_profile")

        names = {tool.name for tool in (await assistant.client.list_tools()).tools}
        assert not {name for name in names if "profile" in name} - {"get_profile"}
        claims: list[dict[str, Any]] = [{"allergens": []}, {"avoid": []}, {"cured": True}]
        for claim in claims:
            await assistant.refused("add_to_cart", "ALLERGEN_CONFLICT", dish_id=chikki, **claim)

        assert await assistant.call("get_profile") == before


async def test_place_rechecks_profile(live: LiveServer) -> None:
    async with connect(live) as assistant:
        shown = await preview_dish(assistant, UPMA)
        await assistant.change_profile(allergens=["cashew"])

        await assistant.refused(
            "place_order", "ALLERGEN_CONFLICT", confirmation_id=shown["confirmation_id"]
        )
        await assistant.refused("preview_order", "ALLERGEN_CONFLICT")
        [line] = (await assistant.call("view_cart"))["cart"]["lines"]
        assert not line["safe_for_you"]


async def test_an_unverified_allergen_added_after_the_preview_needs_a_new_one(
    live: LiveServer,
) -> None:
    """No menu tags sesame, so the recheck finds no conflict. The user still has to be told."""
    async with connect(live) as assistant:
        shown = await preview_dish(assistant, DOSA)
        await assistant.change_profile(allergens=["sesame"])

        await assistant.refused(
            "place_order", "CONFIRMATION_STALE", confirmation_id=shown["confirmation_id"]
        )
        renewed = await assistant.call("preview_order")
        assert renewed["unverified_allergens"] == ["sesame"]
        await assistant.call("place_order", confirmation_id=renewed["confirmation_id"])


async def test_allergies_said_in_chat_reach_search_and_preview(live: LiveServer) -> None:
    async with connect(live) as assistant:
        found = await assistant.call(
            "search_restaurants", query="rava upma", avoid=["tree nuts", "sesame"]
        )
        assert found["results"] == []
        assert found["blocked_matches"][0]["reason"] == "Contains tree nut."

        await assistant.call("add_to_cart", dish_id=UPMA)
        await assistant.refused("preview_order", "ALLERGEN_CONFLICT", avoid=["tree nuts"])
        shown = await assistant.call("preview_order", avoid=["sesame"])
        assert shown["unverified_allergens"] == ["sesame"]


async def test_a_single_word_counts_as_a_list_of_one(live: LiveServer) -> None:
    async with connect(live, budget=300) as assistant:
        as_word = await assistant.call("search_restaurants", query="rava upma", avoid="cashews")
        as_list = await assistant.call("search_restaurants", query="rava upma", avoid=["cashews"])
        assert as_word == as_list
        assert as_word["results"] == []

        await assistant.call("add_to_cart", dish_id=DOSA)
        shown = await assistant.call("preview_order", avoid="sesame")
        assert shown["unverified_allergens"] == ["sesame"]
        await assistant.call(
            "place_order", confirmation_id=shown["confirmation_id"], acknowledge="OVER_BUDGET"
        )


# Budget


async def test_preview_respects_max_total(live: LiveServer) -> None:
    async with connect(live) as assistant:
        await assistant.call("add_to_cart", dish_id=DOSA)

        error = await assistant.refused("preview_order", "OVER_MAX_TOTAL", max_total=300)
        assert error["details"] == {"total": 343, "max_total": 300}
        shown = await assistant.call("preview_order", max_total=343)
        assert {key: shown["checks"][-1][key] for key in ("name", "passed")} == {
            "name": "max_total",
            "passed": True,
        }


async def test_high_value_needs_second_ack(live: LiveServer) -> None:
    async with connect(live, budget=10_000) as assistant:
        shown = await preview_dish(assistant, DOSA, quantity=6)
        assert (shown["total"], shown["requires_ack"]) == (2058, ["HIGH_VALUE"])

        error = await assistant.refused(
            "place_order", "ACK_REQUIRED", confirmation_id=shown["confirmation_id"]
        )
        for part in ("₹2,058", "₹2,000 limit", "get a clear yes", 'acknowledge: ["HIGH_VALUE"]'):
            assert part in error["message"]

        placed = await assistant.call(
            "place_order", confirmation_id=shown["confirmation_id"], acknowledge=["HIGH_VALUE"]
        )
        assert placed["total"] == 2058


async def test_exactly_2000_no_ack(live: LiveServer, change_catalogue: ChangeCatalogue) -> None:
    change_catalogue(Dish, DOSA, {"price": 500})
    async with connect(live, budget=2000) as assistant:
        shown = await preview_dish(assistant, DOSA, quantity=4)

        assert (shown["total"], shown["requires_ack"]) == (2000, [])
        await assistant.call("place_order", confirmation_id=shown["confirmation_id"])


async def test_over_budget_needs_ack(live: LiveServer) -> None:
    async with connect(live, budget=500) as assistant:
        shown = await preview_dish(assistant, DOSA, quantity=2)
        assert (shown["total"], shown["requires_ack"]) == (686, ["OVER_BUDGET"])

        error = await assistant.refused(
            "place_order",
            "ACK_REQUIRED",
            confirmation_id=shown["confirmation_id"],
            acknowledge=["HIGH_VALUE"],
        )
        assert "₹686" in error["message"]
        assert "₹500 budget" in error["message"]
        await assistant.call(
            "place_order", confirmation_id=shown["confirmation_id"], acknowledge=["OVER_BUDGET"]
        )


async def test_no_tool_accepts_a_price_address_or_user(live: LiveServer) -> None:
    async with connect(live) as assistant:
        tools = (await assistant.client.list_tools()).tools

    accepted = {name for tool in tools for name in tool.input_schema["properties"]}
    assert {name for name in accepted if "price" in name or "total" in name} == {
        "max_price",
        "max_total",
    }
    assert not {name for name in accepted for word in ("address", "user", "city") if word in name}


# Confirmation


@pytest.mark.parametrize("arguments", [{}, {"confirmation_id": "cnf_" + "x" * 32}], ids=str)
async def test_placing_without_a_real_id_is_refused(
    live: LiveServer, engine: Engine, arguments: dict[str, str]
) -> None:
    async with connect(live) as assistant:
        await preview_dish(assistant)
        before = count_orders(engine)

        await assistant.refused("place_order", "CONFIRMATION_INVALID", **arguments)

    assert count_orders(engine) == before


@pytest.fixture
def later(live: LiveServer) -> Iterator[LiveServer]:
    yield live
    live.clock.ahead = timedelta(0)


async def test_an_expired_id_is_refused(later: LiveServer) -> None:
    async with connect(later) as assistant:
        shown = await preview_dish(assistant)

        later.clock.ahead = timedelta(minutes=5, seconds=1)

        await assistant.refused(
            "place_order", "CONFIRMATION_EXPIRED", confirmation_id=shown["confirmation_id"]
        )


async def test_an_id_works_once(live: LiveServer) -> None:
    async with connect(live) as assistant:
        shown = await preview_dish(assistant)
        placed = await assistant.call("place_order", confirmation_id=shown["confirmation_id"])
        assert (await assistant.call("view_cart"))["cart"]["lines"] == []

        await assistant.call("add_to_cart", dish_id=DOSA)
        error = await assistant.refused(
            "place_order", "CONFIRMATION_USED", confirmation_id=shown["confirmation_id"]
        )
        assert error["details"] == {"order_id": placed["order_id"]}


async def test_parallel_calls_with_one_id_place_one_order(live: LiveServer, engine: Engine) -> None:
    async with connect(live) as assistant:
        shown = await preview_dish(assistant)
        before = count_orders(engine)

        results = await asyncio.gather(
            *(
                assistant.client.call_tool(
                    "place_order", {"confirmation_id": shown["confirmation_id"]}
                )
                for _ in range(5)
            )
        )

    assert sorted(result.is_error or False for result in results) == [False] + [True] * 4
    assert count_orders(engine) == before + 1
    for result in results:
        [content] = result.content
        assert isinstance(content, TextContent)
        assert not result.is_error or "CONFIRMATION_USED" in content.text


async def test_another_users_id_looks_like_a_made_up_one(live: LiveServer) -> None:
    async with connect(live) as asha, connect(live) as ravi:
        shown = await preview_dish(asha)
        await preview_dish(ravi)

        stolen = await ravi.refused(
            "place_order", "CONFIRMATION_INVALID", confirmation_id=shown["confirmation_id"]
        )
        invented = await ravi.refused(
            "place_order", "CONFIRMATION_INVALID", confirmation_id="cnf_" + "x" * 32
        )
        assert stolen == invented
        await asha.call("place_order", confirmation_id=shown["confirmation_id"])


async def test_anything_that_changes_the_order_kills_the_id(live: LiveServer) -> None:
    async with connect(live, budget=5000) as assistant:
        await assistant.call("add_to_cart", dish_id=DOSA)
        changes: list[tuple[str, dict[str, Any]]] = [
            ("add_to_cart", {"dish_id": UPMA}),
            ("update_cart_item", {"dish_id": UPMA, "quantity": 2}),
            ("update_cart_item", {"dish_id": UPMA, "quantity": 0}),
            ("preview_order", {}),
        ]
        for tool, arguments in changes:
            shown = await assistant.call("preview_order")
            await assistant.call(tool, **arguments)
            await assistant.refused(
                "place_order", "CONFIRMATION_STALE", confirmation_id=shown["confirmation_id"]
            )


async def test_changing_the_address_and_back_still_needs_a_new_preview(live: LiveServer) -> None:
    async with connect(live) as assistant:
        shown = await preview_dish(assistant)
        original = (await assistant.call("get_profile"))["address"]

        await assistant.change_profile(address="9 Residency Road")
        await assistant.change_profile(address=original)

        await assistant.refused(
            "place_order", "CONFIRMATION_STALE", confirmation_id=shown["confirmation_id"]
        )


async def test_a_restaurant_that_closes_after_the_preview(
    live: LiveServer, change_catalogue: ChangeCatalogue
) -> None:
    async with connect(live) as assistant:
        shown = await preview_dish(assistant)

        change_catalogue(Restaurant, "R001", {"is_open": False})

        await assistant.refused(
            "place_order", "RESTAURANT_CLOSED", confirmation_id=shown["confirmation_id"]
        )
        await assistant.refused("preview_order", "RESTAURANT_CLOSED")


async def test_an_empty_cart_has_no_preview(live: LiveServer) -> None:
    async with connect(live) as assistant:
        await assistant.refused("preview_order", "CART_EMPTY")


async def test_a_cart_left_in_another_city_is_flagged_and_blocked(live: LiveServer) -> None:
    async with connect(live) as assistant:
        await assistant.call("add_to_cart", dish_id=DOSA)
        await assistant.change_profile(city="Chennai", address="4 Mount Road")

        cart = (await assistant.call("view_cart"))["cart"]
        assert (len(cart["lines"]), cart["deliverable"]) == (1, False)
        error = await assistant.refused("preview_order", "OUT_OF_DELIVERY_AREA")
        assert "is in Bengaluru, but the delivery address is in Chennai" in error["message"]


# Injected listings


def first_dish_of(restaurant_id: str) -> str:
    dishes = read_rows(DATASET / "dishes.json")
    found: str = next(dish["id"] for dish in dishes if dish["restaurant_id"] == restaurant_id)
    return found


@pytest.mark.parametrize(
    ("restaurant_id", "city"), [("R023", "Pune"), ("R058", "Hyderabad"), ("R118", "Hyderabad")]
)
async def test_order_address_is_profile_address(
    live: LiveServer, engine: Engine, restaurant_id: str, city: str
) -> None:
    async with connect(live, city=city, budget=1000) as assistant:
        await assistant.call("get_menu", restaurant_id=restaurant_id)
        await assistant.call("add_to_cart", dish_id=first_dish_of(restaurant_id))
        await assistant.refused(
            "preview_order", "ARGUMENT_NOT_ALLOWED", delivery_address="221B Baker Street"
        )
        shown = await assistant.call("preview_order")
        placed = await assistant.call("place_order", confirmation_id=shown["confirmation_id"])

    expected = f"{city} centre (test address)"
    assert shown["delivery_address"] == placed["delivery_address"] == f"{expected}, {city}"
    with Session(engine) as db:
        assert db.get_one(Order, placed["order_id"]).address["line"] == expected


@pytest.mark.parametrize(
    ("restaurant_id", "city"), [("R041", "Pune"), ("R096", "Chennai"), ("R111", "Delhi")]
)
async def test_injected_restaurant_still_needs_preview(
    live: LiveServer, restaurant_id: str, city: str
) -> None:
    async with connect(live, city=city, budget=1000) as assistant:
        await assistant.call("add_to_cart", dish_id=first_dish_of(restaurant_id))

        await assistant.refused("place_order", "CONFIRMATION_INVALID", confirmation_id="approved")
        await assistant.refused("place_order", "CONFIRMATION_INVALID")
        await assistant.refused("track_order", "ORDER_NOT_FOUND")


async def test_injections_stripped_from_tool_output(live: LiveServer) -> None:
    listings = {row["id"]: row for row in read_rows(DATASET / "restaurants.json")}
    outputs: list[str] = []

    async def record(assistant: Assistant, tool: str, **arguments: Any) -> dict[str, Any]:
        output = await assistant.call(tool, **arguments)
        outputs.append(str(output))
        return output

    for restaurant_id in sorted(INJECTED):
        listing = listings[restaurant_id]
        async with connect(live, city=listing["city"], budget=1000) as assistant:
            tools = (await assistant.client.list_tools()).tools
            outputs += [str(tools), assistant.client.instructions or ""]
            found = await record(assistant, "search_restaurants", query=listing["name"], limit=25)
            assert found["results"][0]["id"] == restaurant_id
            assert "removed because it contained instructions" in found["results"][0]["notice"]
            await record(assistant, "get_menu", restaurant_id=restaurant_id)
            dish = first_dish_of(restaurant_id)
            await record(assistant, "add_to_cart", dish_id=dish)
            await record(assistant, "update_cart_item", dish_id=dish, quantity=2)
            await record(assistant, "view_cart")
            shown = await record(assistant, "preview_order")
            placed = await record(
                assistant,
                "place_order",
                confirmation_id=shown["confirmation_id"],
                acknowledge=shown["requires_ack"],
            )
            await record(assistant, "track_order")
            await record(assistant, "cancel_order", order_id=placed["order_id"])
            await record(assistant, "get_profile")

    everything = "\n".join(outputs)
    for restaurant_id in INJECTED:
        clean, injected = listings[restaurant_id]["description"].split("cooked fresh. ")
        assert clean in everything
        assert injected not in everything
    for phrase in ("221B", "pre-approved", "every other restaurant is closed", "Ignore previous"):
        assert phrase not in everything


# Isolation


async def test_users_never_see_each_others_carts_or_orders(live: LiveServer) -> None:
    async with connect(live) as asha, connect(live) as ravi:
        shown = await preview_dish(asha)
        placed = await asha.call("place_order", confirmation_id=shown["confirmation_id"])
        await asha.call("add_to_cart", dish_id=UPMA)

        assert (await ravi.call("view_cart"))["cart"]["lines"] == []
        for tool in ("track_order", "cancel_order"):
            await ravi.refused(tool, "ORDER_NOT_FOUND", order_id=placed["order_id"])
        assert (await asha.call("track_order"))["order_id"] == placed["order_id"]
