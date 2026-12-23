"""What the website gets back after a reload, compared with what was streamed the first time."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest

from app.agent.shop import Shop, ShopUnavailable
from tests.genie_chat import (
    DOSA,
    LEMON_RICE,
    Answer,
    Diner,
    ScriptedModel,
    add,
    calls,
    order_dosa,
    preview,
    says,
    sit_down,
)
from tests.live_server import LiveServer, connect


def streamed_steps(answer: Answer) -> list[tuple[Any, ...]]:
    results = {result["id"]: result for result in answer.all("tool_result")}
    return [
        (call["tool"], call["label"], *(results[call["id"]][key] for key in ("ok", "summary")))
        for call in answer.all("tool_call")
    ]


def saved_steps(message: dict[str, Any]) -> list[tuple[Any, ...]]:
    return [(step["tool"], step["label"], step["ok"], step["summary"]) for step in message["steps"]]


async def test_an_empty_chat_has_everything_but_nothing_in_it(diner: Diner) -> None:
    saved = await diner.saved_chat()

    assert saved["messages"] == saved["cart"]["lines"] == []
    assert (saved["preview"], saved["placed"], saved["busy"]) == (None, None, False)


async def test_a_waiting_ticket_comes_back_whole(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    async with sit_down(genie_server, model, allergens=["sesame"]) as diner:
        shown = await order_dosa(diner)

        saved = await diner.saved_chat()

    assert saved["preview"] == shown.one("preview")
    assert [line["veg_type"] for line in saved["cart"]["lines"]] == ["veg"]
    assert saved["cart"]["restaurant_rating"] is not None
    live_cart = shown.one("cart")["cart"]
    assert saved["cart"]["lines"] == live_cart["lines"]
    asked, answered = saved["messages"]
    assert (asked["role"], asked["text"], asked["by_button"]) == ("user", "a dosa please", False)
    assert (answered["role"], answered["text"]) == ("assistant", shown.text)
    assert saved_steps(answered) == streamed_steps(shown)


async def test_steps_stay_with_the_reply_they_belong_to(diner: Diner) -> None:
    first = await diner.say(
        "what do they have?", calls(("get_menu", {"restaurant_id": "R001"})), says("Dosas.")
    )
    refused = await diner.say("hello", calls(("get_menu", {"restaurant_id": "R999"})), says("Hm."))
    ticket = await order_dosa(diner)
    placed = await diner.press_order(ticket.one("preview")["confirmation_id"])

    messages = (await diner.saved_chat())["messages"]

    replies = [message for message in messages if message["role"] == "assistant"]
    assert [saved_steps(reply) for reply in replies] == [
        streamed_steps(answer) for answer in (first, refused, ticket, placed)
    ]
    assert replies[1]["steps"][0]["code"] == "RESTAURANT_NOT_FOUND"
    assert [step["tool"] for step in replies[-1]["steps"]] == ["place_order"]
    assert [message["by_button"] for message in messages if message["role"] == "user"] == [
        False,
        False,
        False,
        True,
    ]


async def test_a_placed_order_comes_back_with_its_ticket(diner: Diner) -> None:
    ticket = (await order_dosa(diner)).one("preview")
    order = (await diner.say("yes")).one("order")

    saved = await diner.saved_chat()

    assert saved["placed"] == {"order": order, "ticket": ticket}
    assert (saved["preview"], saved["cart"]["lines"]) == (None, [])


async def test_an_order_whose_answer_got_lost_still_shows(
    diner: Diner, monkeypatch: pytest.MonkeyPatch
) -> None:
    ticket = (await order_dosa(diner)).one("preview")
    call = Shop.call

    async def lose_the_answer(shop: Shop, tool: str, **arguments: Any) -> dict[str, Any]:
        result = await call(shop, tool, **arguments)
        if tool == "place_order":
            raise ShopUnavailable(tool)
        return result

    monkeypatch.setattr(Shop, "call", lose_the_answer)
    assert (await diner.press_order(ticket["confirmation_id"])).ending == "SHOP_UNAVAILABLE"

    saved = await diner.saved_chat()

    order = await diner.latest_order()
    assert order is not None
    assert saved["placed"]["order"]["order_id"] == order["order_id"]
    assert saved["placed"]["ticket"] == ticket
    assert saved["preview"] is None


async def expire(diner: Diner) -> None:
    diner.server.clock.ahead = timedelta(minutes=6)


async def change_the_cart(diner: Diner) -> None:
    await diner.http.post("/api/cart/items", json={"dish_id": DOSA})


async def change_the_profile(diner: Diner) -> None:
    await diner.change_profile(allergens=["sesame"])


async def preview_elsewhere(diner: Diner) -> None:
    async with connect(diner.server, token=diner.token) as assistant:
        await assistant.call("preview_order")


@pytest.mark.parametrize("spoil", [expire, change_the_cart, change_the_profile, preview_elsewhere])
async def test_a_ticket_that_can_no_longer_be_ordered_is_left_out(diner: Diner, spoil: Any) -> None:
    await order_dosa(diner)
    await spoil(diner)

    saved = await diner.saved_chat()

    assert saved["preview"] is None
    assert saved["cart"]["lines"]


async def test_a_new_profile_shows_on_the_saved_cart(diner: Diner) -> None:
    await diner.say("lemon rice", calls(add(LEMON_RICE)), says("Added."))
    await diner.change_profile(allergens=["peanut"])

    [line] = (await diner.saved_chat())["cart"]["lines"]

    assert not line["safe_for_you"]
    assert line["allergens"] == ["peanut"]


async def test_a_reply_that_was_cut_off_is_missing_and_its_steps_are_not(diner: Diner) -> None:
    held = asyncio.Event()
    request = asyncio.create_task(
        diner.say("a dosa", calls(add()), calls(preview(), wait_for=held))
    )
    while len(diner.model.requests) < 2:  # noqa: ASYNC110 - the script has no event for this
        await asyncio.sleep(0.01)
    assert (await diner.saved_chat())["busy"]

    request.cancel()
    async with asyncio.timeout(5):
        while (await diner.saved_chat())["busy"]:  # noqa: ASYNC110
            await asyncio.sleep(0.01)

    diner.model.steps.clear()
    [_, reply] = (await diner.saved_chat())["messages"]
    assert reply["text"] == ""
    assert [step["tool"] for step in reply["steps"]] == ["add_to_cart"]


async def test_nobody_else_can_read_it(
    genie_server: LiveServer, model: ScriptedModel, diner: Diner
) -> None:
    async with sit_down(genie_server, model) as stranger:
        answer = await stranger.http.get(diner.chat_url)
    assert (answer.status_code, answer.json()["code"]) == (404, "CONVERSATION_NOT_FOUND")
