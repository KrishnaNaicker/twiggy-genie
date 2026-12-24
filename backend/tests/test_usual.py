"""The usual: from the user's own orders only, and checked like any other order."""

import json
from datetime import timedelta
from typing import Any

import pytest

from app.agent.shop import Shop, ShopUnavailable
from app.db.models import Dish, Restaurant
from tests.genie_chat import (
    DOSA,
    IDLI,
    LEMON_RICE,
    Answer,
    Diner,
    ScriptedModel,
    add,
    calls,
    preview,
    says,
    sit_down,
)
from tests.live_server import LiveServer


async def order(diner: Diner, *dishes: tuple[str, dict[str, Any]]) -> str:
    """Place a real order in a chat of its own, and return its id."""
    await diner.new_chat()
    shown = await diner.say("food please", calls(*dishes), calls(preview()))
    ticket = shown.one("preview")
    placed = await diner.press_order(
        ticket["confirmation_id"], *[need["id"] for need in ticket["needs"]]
    )
    order_id: str = placed.one("order")["order_id"]
    diner.server.clock.ahead += timedelta(seconds=1)
    return order_id


async def offered(diner: Diner) -> dict[str, Any] | None:
    await diner.new_chat()
    usual: dict[str, Any] | None = (await diner.saved_chat())["usual"]
    return usual


async def press_usual(diner: Diner) -> Answer:
    return diner.read(await diner.http.post(f"{diner.chat_url}/usual"))


async def test_two_orders_from_one_place_make_a_usual(diner: Diner) -> None:
    assert await offered(diner) is None
    await order(diner, add(DOSA, 2), add(IDLI))
    assert await offered(diner) is None
    await order(diner, add(IDLI), add(DOSA, 2))

    assert await offered(diner) == {
        "restaurant_id": "R001",
        "restaurant_name": "Chaat Hub 1",
        "lines": [
            {"dish_id": DOSA, "name": "Mysore Masala Dosa", "quantity": 2},
            {"dish_id": IDLI, "name": "Idli Sambar", "quantity": 1},
        ],
        "total": 972,
    }


async def test_pressing_it_shows_a_ticket_and_waits_for_a_yes(diner: Diner) -> None:
    await order(diner, add(DOSA), add(IDLI))
    last = await order(diner, add(DOSA), add(IDLI))
    asked = len(diner.model.requests)
    await diner.new_chat()

    shown = await press_usual(diner)

    assert shown.tools == ["add_to_cart", "add_to_cart", "preview_order"]
    assert shown.ending == "awaiting_yes"
    assert shown.text.startswith("Here's your usual, checked again today. 1 Mysore Masala Dosa and")
    assert "over your ₹500 budget" in shown.text
    assert shown.text.endswith("Shall I place the order?")
    assert len(diner.model.requests) == asked
    latest = await diner.latest_order()
    assert latest is not None
    assert latest["order_id"] == last

    # It is a ticket like any other: over the budget it takes a second yes.
    assert (await diner.say("yes")).ending == "awaiting_yes"
    assert (await diner.say("yes")).ending == "ordered"
    [pressed, *_] = (await diner.saved_chat())["messages"]
    assert (pressed["text"], pressed["by_button"]) == ("Asked for the usual.", True)


async def test_cancelled_orders_do_not_count(diner: Diner) -> None:
    await order(diner, add())
    cancelled = await order(diner, add())
    response = await diner.http.post(f"/api/orders/{cancelled}/cancel")
    assert response.status_code == 200

    assert await offered(diner) is None


async def test_nobody_gets_another_persons_usual(
    genie_server: LiveServer, model: ScriptedModel, diner: Diner
) -> None:
    await order(diner, add())
    await order(diner, add())

    async with sit_down(genie_server, model) as stranger:
        assert await offered(stranger) is None
        assert (await press_usual(stranger)).ending == "answered"
        assert await stranger.cart_total() == 0
        # Nor through somebody else's chat.
        await diner.new_chat()
        response = await stranger.http.post(f"{diner.chat_url}/usual")
        assert response.status_code == 404


async def test_the_basket_ordered_most_wins_and_then_the_latest(diner: Diner) -> None:
    for dish in (DOSA, IDLI, DOSA):
        await order(diner, add(dish))
    usual = await offered(diner)
    assert usual is not None
    assert [line["dish_id"] for line in usual["lines"]] == [DOSA]

    await order(diner, add(IDLI))
    usual = await offered(diner)
    assert usual is not None
    assert [line["dish_id"] for line in usual["lines"]] == [IDLI]


@pytest.mark.parametrize(
    "changes",
    [{"allergens": ["peanut"]}, {"diet": "jain"}, {"city": "Delhi", "address": "Barakhamba Road"}],
    ids=["allergy", "diet", "city"],
)
async def test_a_new_profile_takes_it_away(diner: Diner, changes: dict[str, Any]) -> None:
    dishes = [add(LEMON_RICE), add(DOSA)]
    await order(diner, *dishes)
    await order(diner, *dishes)
    assert await offered(diner) is not None

    await diner.change_profile(**changes)

    assert await offered(diner) is None
    pressed = await press_usual(diner)
    assert pressed.text == "Your usual can't be ordered today. What would you like instead?"
    assert (pressed.tools, await diner.cart_total()) == ([], 0)


async def test_a_closed_place_is_not_offered(diner: Diner, change_catalogue: Any) -> None:
    await order(diner, add())
    await order(diner, add())
    change_catalogue(Restaurant, "R001", {"is_open": False})

    assert await offered(diner) is None


async def test_it_has_todays_price(diner: Diner, change_catalogue: Any) -> None:
    await order(diner, add())
    await order(diner, add())
    change_catalogue(Dish, DOSA, {"price": 410})

    usual = await offered(diner)
    assert usual is not None
    assert usual["total"] == 410
    assert (await press_usual(diner)).one("preview")["total"] == 410


async def test_a_cart_that_is_in_use_is_left_alone(diner: Diner) -> None:
    await order(diner, add())
    await order(diner, add())
    assert await offered(diner) is not None
    # Filled in another tab since the offer was made.
    await diner.http.post("/api/cart/items", json={"dish_id": IDLI})

    pressed = await press_usual(diner)

    assert pressed.text == "Your cart already has something, so I left it as it is."
    assert await diner.cart_total() == 286
    assert (await diner.saved_chat())["usual"] is None
    assert await offered(diner) is None


async def test_nothing_stays_in_the_cart_if_a_dish_is_refused_after_all(
    diner: Diner, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.agent.limited_shop import LimitedShop
    from app.agent.shop import ToolFailure

    await order(diner, add(DOSA), add(IDLI))
    await order(diner, add(DOSA), add(IDLI))
    await diner.new_chat()
    real = LimitedShop.add_to_cart

    async def sold_out(self: LimitedShop, **wanted: Any) -> dict[str, Any]:
        if wanted["dish_id"] == IDLI:
            raise ToolFailure("RESTAURANT_CLOSED", "Closed just now.")
        return await real(self, **wanted)

    monkeypatch.setattr(LimitedShop, "add_to_cart", sold_out)

    pressed = await press_usual(diner)

    assert pressed.ending == "answered"
    assert await diner.cart_total() == 0


async def test_claude_hears_of_it_once_and_only_if_there_is_one(diner: Diner) -> None:
    await order(diner, add())
    assert "usual_order" not in json.dumps(diner.model.requests[0].messages)
    await order(diner, add())
    await diner.new_chat()

    await diner.say("my usual please", calls(add()), calls(preview()))
    first = json.dumps(diner.model.requests[-1].messages[0])
    assert "usual_order_if_they_ask_for_it" in first
    assert DOSA in first

    await diner.say("is it spicy?", says("Yes."))
    assert "usual_order" not in json.dumps(diner.model.requests[-1].messages[-1])


async def test_the_usual_in_hinglish(diner: Diner) -> None:
    await order(diner, add())
    await order(diner, add())
    await diner.new_chat()
    await diner.say("mujhe kya lena chahiye", says("Kuch bhi."))

    assert (await press_usual(diner)).text.startswith("Yeh raha aapka usual,")


async def drop_after_the_first_dish(diner: Diner, monkeypatch: pytest.MonkeyPatch) -> Answer:
    """Press the button, and lose the connection to the shop after one dish."""
    real = Shop.call
    added: list[str] = []

    async def call(self: Shop, tool: str, /, **arguments: Any) -> dict[str, Any]:
        if tool == "add_to_cart":
            if added:
                raise ShopUnavailable("add_to_cart")
            added.append(arguments["dish_id"])
        return await real(self, tool, **arguments)

    with monkeypatch.context() as patch:
        patch.setattr(Shop, "call", call)
        return await press_usual(diner)


async def test_pressing_the_usual_again_finishes_it(
    diner: Diner, monkeypatch: pytest.MonkeyPatch
) -> None:
    dishes = [add(DOSA, 2), add(IDLI)]
    await order(diner, *dishes)
    await order(diner, *dishes)
    await diner.new_chat()
    cut_off = await drop_after_the_first_dish(diner, monkeypatch)
    assert cut_off.ending == "SHOP_UNAVAILABLE"
    assert await diner.cart_total() == 686

    again = await press_usual(diner)

    assert again.ending == "awaiting_yes"
    lines = again.one("preview")["cart"]["lines"]
    assert [(line["dish_id"], line["quantity"]) for line in lines] == [(DOSA, 2), (IDLI, 1)]


async def test_a_cart_with_anything_else_in_it_is_still_left_alone(diner: Diner) -> None:
    await order(diner, add(DOSA), add(IDLI))
    await order(diner, add(DOSA), add(IDLI))
    await diner.new_chat()
    for dish in (DOSA, LEMON_RICE):
        await diner.http.post("/api/cart/items", json={"dish_id": dish})
    before = await diner.cart_total()

    assert (await press_usual(diner)).ending == "answered"
    assert await diner.cart_total() == before
