"""Chat limits, checked against the real MCP server and the seeded menus."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import pytest

from app.agent.limited_shop import LimitedShop, Offer, OverLimit
from app.agent.shop import Shop, ShopUnavailable, ToolFailure, open_shop
from app.domain.chat_limits import ChatLimits, Diet, find_limits
from app.services.availability import HIDDEN_BY_FILTERS
from tests.live_server import LiveServer

SOUTH_INDIAN = "R001"
DOSA = "D0001"  # ₹343, no tagged allergens, not Jain-friendly
LEMON_RICE = "D0010"  # ₹228, peanut


@asynccontextmanager
async def shopping(
    live: LiveServer, limits: ChatLimits, **profile: Any
) -> AsyncIterator[LimitedShop]:
    async with open_shop(f"{live.url}/mcp", await live.new_token(**profile)) as shop:
        yield LimitedShop(shop, limits)


async def test_search_applies_every_limit(live: LiveServer) -> None:
    limits = ChatLimits(diet="jain", avoid=["dairy"], max_total=250, max_eta_minutes=45)

    async with shopping(live, limits) as shop:
        found = await shop.search_restaurants(max_price=900)

    dishes = [dish for match in found["results"] for dish in match["top_matches"]]
    assert dishes
    for dish in dishes:
        assert dish["jain_friendly"]
        assert "dairy" not in dish["allergens"]
        assert dish["price"] <= 250
        assert dish["eta_minutes"] <= 45


@pytest.mark.parametrize("diet", ["jain", "eggetarian", "veg"])
async def test_no_higher_price_is_promised_for_a_diet_said_in_chat(
    live: LiveServer, diet: Diet
) -> None:
    """Delhi's dal makhani starts at ₹184, and none of it is Jain."""
    async with shopping(live, ChatLimits(diet=diet), city="Delhi") as shop:
        found = await shop.search_restaurants(query="dal makhani", max_price=100)

    assert found["results"] == []
    assert found["availability"] is None
    assert "₹" not in found["empty_reason"]
    assert f"the {diet} diet set in this chat" in found["empty_reason"]


async def test_the_hint_stays_when_the_chat_has_no_diet_of_its_own(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(max_total=100), city="Delhi") as shop:
        found = await shop.search_restaurants(query="dal makhani")
    assert "It starts at ₹184" in found["availability"]

    async with shopping(live, ChatLimits(), city="Delhi", diet="jain") as shop:
        found = await shop.search_restaurants(query="dal makhani", max_price=100)
    assert "at any price all of it conflicts" in found["availability"]


@pytest.mark.parametrize("wanted", [{"query": "gulab jamun"}, {"cuisine": "Desserts"}])
async def test_a_dish_nobody_sells_is_still_final_with_a_diet_in_the_chat(
    live: LiveServer, wanted: dict[str, str]
) -> None:
    """That holds for every diet, and without it Genie would offer to raise the limit again."""
    async with shopping(live, ChatLimits(diet="jain"), city="Mumbai") as shop:
        found = await shop.search_restaurants(max_price=150, **wanted)

    assert "at any price" in found["empty_reason"]
    assert "That is final" in found["empty_reason"]


async def test_similar_dishes_still_come_with_the_news_that_nobody_sells_the_right_one(
    live: LiveServer,
) -> None:
    said = find_limits("i'm jain")
    assert said.diet == "jain"
    async with shopping(live, said, city="Delhi") as shop:
        found = await shop.search_restaurants(query="paneer biryani")

    assert found["results"] and not found["exact_match"]
    assert (
        "No open restaurant in Delhi sells 'paneer biryani' at any price" in found["availability"]
    )


async def test_similar_dishes_come_without_a_promise_of_a_higher_price(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(diet="jain"), city="Mumbai") as shop:
        found = await shop.search_restaurants(query="chicken biryani", max_price=250)

    assert HIDDEN_BY_FILTERS not in f"{found['availability']} {found['empty_reason']}"


async def test_a_stricter_search_than_the_limits_is_kept(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(max_total=400)) as shop:
        found = await shop.search_restaurants(max_price=200, avoid="egg")

    assert found["applied_filters"]["max_price"] == 200
    assert found["applied_filters"]["avoid"] == ["egg"]


async def test_menus_mark_what_the_chat_rules_out(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(avoid=["peanut"], max_dish_price=300)) as shop:
        menu = await shop.get_menu(SOUTH_INDIAN)

    for dish in menu["dishes"]:
        allowed = "peanut" not in dish["allergens"] and dish["price"] <= 300
        assert dish["safe_for_you"] == allowed


@pytest.mark.parametrize("dish_id", [LEMON_RICE, f" {LEMON_RICE} ", LEMON_RICE.lower()])
async def test_add_refuses_an_allergen_named_in_chat(live: LiveServer, dish_id: str) -> None:
    async with shopping(live, ChatLimits(avoid=["peanut"])) as shop:
        with pytest.raises(ToolFailure) as refusal:
            await shop.add_to_cart(dish_id=dish_id, restaurant_id=SOUTH_INDIAN)

        assert refusal.value.code == "CHAT_LIMIT"
        assert (await shop.view_cart())["lines"] == []


async def test_add_refuses_a_dish_outside_the_chat_diet(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(diet="jain")) as shop:
        with pytest.raises(ToolFailure) as refusal:
            await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)

    assert refusal.value.code == "CHAT_LIMIT"


async def test_the_total_limit_covers_the_whole_order(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(max_total=400)) as shop:
        await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)

        with pytest.raises(OverLimit) as by_adding:
            await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)
        with pytest.raises(OverLimit) as by_updating:
            await shop.update_cart_item(dish_id=DOSA, quantity=2)

        assert by_adding.value.offer == by_updating.value.offer == Offer("max_total", 686)
        assert "₹686" in by_updating.value.message
        assert (await shop.view_cart())["total"] == 343


async def test_a_per_dish_limit_allows_several_plates(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(max_dish_price=350)) as shop:
        await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN, quantity=3)
        shop.limits = ChatLimits(max_dish_price=300)

        with pytest.raises(OverLimit) as refusal:
            await shop.preview_order()

    assert refusal.value.offer == Offer("max_dish_price", 343)


async def test_a_time_limit_is_enforced(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(max_eta_minutes=5)) as shop:
        with pytest.raises(OverLimit) as refusal:
            await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)

    assert refusal.value.offer.limit == "max_eta_minutes"


async def test_removing_food_is_always_allowed(live: LiveServer) -> None:
    async with shopping(live, ChatLimits()) as shop:
        await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN, quantity=3)
        shop.limits = ChatLimits(diet="jain", max_total=100)

        assert (await shop.update_cart_item(dish_id=DOSA, quantity=1))["cart"]["total"] == 343
        assert (await shop.update_cart_item(dish_id=DOSA, quantity=0))["cart"]["lines"] == []


@pytest.mark.parametrize(
    ("limits", "code"),
    [
        (ChatLimits(diet="jain"), "CHAT_LIMIT"),
        (ChatLimits(max_total=300), "OVER_CHAT_LIMIT"),
        (ChatLimits(max_eta_minutes=5), "OVER_CHAT_LIMIT"),
    ],
)
async def test_preview_checks_a_cart_filled_before_the_limit(
    live: LiveServer, limits: ChatLimits, code: str
) -> None:
    async with shopping(live, ChatLimits()) as shop:
        await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)
        shop.limits = limits

        with pytest.raises(ToolFailure) as refusal:
            await shop.preview_order()

    assert refusal.value.code == code


async def test_preview_sends_the_limits_to_the_server(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(avoid=["kiwi"], max_total=400)) as shop:
        await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)
        preview = await shop.preview_order()

    assert preview["unverified_allergens"] == ["kiwi"]
    assert "max_total" in [check["name"] for check in preview["checks"]]


async def test_the_servers_own_refusals_come_through(live: LiveServer) -> None:
    async with shopping(live, ChatLimits(), diet="jain") as shop:
        with pytest.raises(ToolFailure) as wrong_diet:
            await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)
        with pytest.raises(ToolFailure) as wrong_restaurant:
            await shop.add_to_cart(dish_id=DOSA, restaurant_id="R011")
        with pytest.raises(ToolFailure) as empty:
            await shop.preview_order()

    assert wrong_diet.value.code == "DIET_CONFLICT"
    assert wrong_restaurant.value.code == "DISH_RESTAURANT_MISMATCH"
    assert empty.value.code == "CART_EMPTY"


async def test_the_ticket_shows_facts_from_the_menu(live: LiveServer) -> None:
    async with shopping(live, ChatLimits()) as shop:
        await shop.search_restaurants(query="Mysore Masala Dosa")
        await shop.add_to_cart(dish_id=DOSA, restaurant_id=SOUTH_INDIAN)
        ticket = await shop.describe_cart(await shop.view_cart())

    [line] = ticket["lines"]
    assert (line["veg_type"], line["spice_level"], line["allergens"]) == ("veg", 4, [])


async def test_an_unreachable_server_is_not_a_refusal() -> None:
    class Dead:
        async def call_tool(self, tool: str, arguments: dict[str, Any]) -> None:
            raise TimeoutError

    with pytest.raises(ShopUnavailable):
        await Shop(Dead()).call("view_cart")  # type: ignore[arg-type]
