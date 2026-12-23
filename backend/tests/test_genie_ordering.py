"""The yes-gate: when Genie may place an order, and when it has to ask (again)."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import Engine, text

from app.agent.shop import Shop
from tests.genie_chat import (
    DOSA,
    IDLI,
    LEMON_RICE,
    Diner,
    ScriptedModel,
    Step,
    add,
    calls,
    order_dosa,
    preview,
    says,
    sit_down,
)
from tests.live_server import LiveServer, connect


async def test_a_yes_places_the_order_without_the_model(diner: Diner) -> None:
    shown = await order_dosa(diner)
    assert shown.names == [
        *("tool_call", "tool_result", "cart"),
        *("tool_call", "tool_result", "preview"),
        *("text", "done"),
    ]
    assert shown.ending == "awaiting_yes"
    assert shown.text.startswith("A crisp dosa for you.\n\n1 Mysore Masala Dosa from Chaat Hub 1.")
    assert shown.text.endswith("Shall I place the order?")
    assert await diner.latest_order() is None

    placed = await diner.say("haan ji")

    assert placed.names == ["tool_call", "tool_result", "order", "text", "done"]
    assert (placed.tools, placed.ending) == (["place_order"], "ordered")
    order = await diner.latest_order()
    assert order is not None
    assert placed.one("order")["order_id"] == order["order_id"]
    assert order["order_id"] in placed.text


async def test_the_model_is_later_told_that_the_order_was_placed(diner: Diner) -> None:
    await order_dosa(diner)
    placed = await diner.say("yes")

    await diner.say("thanks, is it spicy?", says("Quite spicy, 4 out of 5."))

    history = diner.model.requests[-1].messages
    assert [message["role"] for message in history[-3:]] == ["user", "assistant", "user"]
    assert history[-2]["content"] == [{"type": "text", "text": placed.text}]


async def test_the_model_never_gets_place_order(diner: Diner) -> None:
    await diner.say("hello", says("Hi! What would you like?"))
    offered = {tool["name"] for tool in diner.model.requests[0].tools}
    assert "place_order" not in offered
    assert {"search_restaurants", "preview_order", "ask_user", "save_limits"} <= offered

    await order_dosa(diner)
    forced = await diner.say(
        "hmm", calls(("place_order", {"confirmation_id": "cnf_x"})), says("Take your time.")
    )

    assert forced.failures == ["UNKNOWN_TOOL"]
    assert await diner.latest_order() is None


async def test_yes_but_make_it_two_is_a_change_and_not_a_yes(diner: Diner) -> None:
    first = await order_dosa(diner)

    changed = await diner.say(
        "yes but make it two",
        calls(("update_cart_item", {"dish_id": DOSA, "quantity": 2})),
        calls(preview("Two it is.")),
    )

    assert changed.ending == "awaiting_yes"
    assert changed.one("preview")["total"] == 686
    old_id = first.one("preview")["confirmation_id"]
    assert changed.one("preview")["confirmation_id"] != old_id
    assert await diner.latest_order() is None


async def test_a_loose_yes_after_other_talk_goes_to_the_model(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.say("how spicy is it?", says("Spice 4 of 5. Lassi would cool it down."))

    unclear = await diner.say("ok", says("Your dosa is still waiting."))
    assert unclear.ending == "answered"
    assert await diner.latest_order() is None

    placed = await diner.say("place the order")
    assert placed.ending == "ordered"


TIKKA = "Shall I get paneer tikka instead?"


@pytest.mark.parametrize(
    "reply",
    [
        says(f"The dosa is quite spicy. {TIKKA}"),
        says("It's spicy. I can swap it for paneer tikka if you like."),
        says("It's spicy. Say yes and I'll swap it."),
        says("Want a lassi with that"),
        says("Raita lena hai kya"),
        calls(("ask_user", {"question": TIKKA})),
    ],
    ids=["question", "offer", "say yes", "want", "hinglish", "ask_user"],
)
async def test_a_late_order_command_may_answer_another_question(diner: Diner, reply: Step) -> None:
    first = await order_dosa(diner)
    await diner.say("is it very spicy?", reply)

    answer = await diner.say("yes place it")

    assert (answer.tools, answer.ending) == (["preview_order"], "awaiting_yes")
    assert answer.text.startswith("Just to be sure, this is the ticket as it stands. 1 Mysore")
    assert answer.one("preview")["confirmation_id"] != first.one("preview")["confirmation_id"]
    assert await diner.latest_order() is None

    assert (await diner.say("yes")).ending == "ordered"


async def test_a_late_order_command_after_a_broken_reply_asks_again(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.say("is it very spicy?", says("Shall I get paneer ti", fails=True))

    answer = await diner.say("yes place it")

    assert answer.ending == "awaiting_yes"
    assert await diner.latest_order() is None


async def test_the_ticket_asks_one_question_only(diner: Diner) -> None:
    chatty = preview("The upma has nuts, so I left it out. Want raita too?")

    answer = await diner.say("a dosa", calls(add()), calls(chatty))

    assert answer.text.startswith("The upma has nuts, so I left it out.\n\n1 Mysore Masala Dosa")
    assert answer.text.count("?") == 1


async def test_a_cart_change_after_the_preview_cancels_the_yes(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.say("add an idli", calls(add(IDLI)), says("Added an idli."))

    answer = await diner.say("yes", calls(preview("Here's both.")))

    assert answer.ending == "awaiting_yes"
    assert answer.one("preview")["total"] == 343 + 286
    assert await diner.latest_order() is None


async def test_changes_in_the_same_reply_after_the_preview_reopen_it(diner: Diner) -> None:
    answer = await diner.say("a dosa", calls(add(), preview(), add(IDLI)), says("Added both."))

    assert answer.ending == "answered"
    assert (await diner.say("yes", says("One moment."))).tools == []


async def test_over_budget_takes_exactly_two_yeses(diner: Diner) -> None:
    await order_dosa(diner, quantity=2)

    first = await diner.say("yes")
    assert first.names == ["text", "done"]
    assert first.ending == "awaiting_yes"
    assert "₹686, which is over your ₹500 budget" in first.text
    assert await diner.latest_order() is None

    second = await diner.say("yes")
    assert second.ending == "ordered"


async def test_one_question_names_every_open_point(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    async with sit_down(genie_server, model, allergens=["sesame", "kiwi"]) as diner:
        shown = await order_dosa(diner, quantity=6)
        assert [need["id"] for need in shown.one("preview")["needs"]] == [
            *("HIGH_VALUE", "OVER_BUDGET", "UNVERIFIED_ALLERGENS")
        ]

        first = await diner.say("yes")
        for point in ("₹2,058", "above ₹2,000", "over your ₹500 budget", "kiwi or sesame"):
            assert point in first.text
        assert first.text.count("?") == 1

        assert (await diner.say("haan, kar do")).ending == "ordered"


@pytest.mark.parametrize("claim", ["Safe for you.", "No Sesame in this one.", "Allergy friendly."])
async def test_genie_never_vouches_for_an_unconfirmed_allergen(
    genie_server: LiveServer, model: ScriptedModel, claim: str
) -> None:
    async with sit_down(genie_server, model, allergens=["sesame"]) as diner:
        answer = await diner.say("a dosa", calls(add()), calls(preview(claim)))
        assert claim not in answer.text
        assert "Not confirmed: sesame" in answer.text

        plain = await diner.say("show me again", calls(preview("Crisp and spicy.")))
        assert plain.text.startswith("Crisp and spicy.")


RICE = (calls(add(LEMON_RICE)), calls(preview("Here you go.")))


async def test_an_allergen_the_user_named_is_pointed_out(diner: Diner) -> None:
    """Nothing here is a limit that code could read, and the scripted model saves none either."""
    await diner.say("peanuts make my kid ill", says("Sorry to hear that. What would you like?"))

    shown = await diner.say("lemon rice", *RICE)

    assert shown.one("preview")["mentioned_allergens"] == [
        {"dish_id": LEMON_RICE, "name": "Lemon Rice (Regular)", "allergens": ["peanut"]}
    ]
    assert shown.one("preview")["needs"] == []
    assert shown.text.endswith(
        "Lemon Rice (Regular) contains peanut, which you mentioned. Shall I place the order?"
    )
    assert (await diner.say("yes")).ending == "ordered"


async def test_a_dish_asked_for_by_name_is_not_pointed_out(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    egg_rice = {"dish_id": "D0464", "restaurant_id": "R019"}
    async with sit_down(genie_server, model, diet="eggetarian") as diner:
        shown = await diner.say(
            "egg fried rice", calls(("add_to_cart", egg_rice)), calls(preview("A large one."))
        )
        assert shown.one("preview")["cart"]["lines"][0]["name"] == "Egg Fried Rice (Large)"
        assert shown.one("preview")["mentioned_allergens"] == []
        assert "you mentioned" not in shown.text

        # A question about the egg itself brings the warning back before anything is ordered.
        await diner.say("wait, is there egg in it?", says("Yes, there is."))
        late = await diner.say("place the order")
        assert "Egg Fried Rice (Large) contains egg, which you mentioned." in late.text
        assert await diner.latest_order() is None


NAMED_LATE = ["i react badly to peanuts", "does it have peanut?"]


@pytest.mark.parametrize("message", NAMED_LATE)
@pytest.mark.parametrize("button", [False, True], ids=["chat", "button"])
async def test_an_allergen_named_after_the_ticket_needs_a_new_one(
    diner: Diner, message: str, button: bool
) -> None:
    old = await diner.say("lemon rice", *RICE)
    assert old.one("preview")["mentioned_allergens"] == []
    ticket = old.one("preview")["confirmation_id"]
    await diner.say(message, says("Okay."))

    late = await (diner.press_order(ticket) if button else diner.say("place the order"))

    assert (late.tools, late.ending) == (["preview_order"], "awaiting_yes")
    assert "Lemon Rice (Regular) contains peanut, which you mentioned." in late.text
    assert late.one("preview")["mentioned_allergens"][0]["allergens"] == ["peanut"]
    assert late.one("preview")["confirmation_id"] != ticket
    assert await diner.latest_order() is None

    # The old ticket stays dead, and one yes to the new one is enough.
    fresh = late.one("preview")["confirmation_id"]
    placed = await (diner.press_order(fresh) if button else diner.say("yes"))
    assert placed.ending == "ordered"


@pytest.mark.parametrize("button", [False, True], ids=["chat", "button"])
async def test_a_ticket_that_already_warned_is_not_shown_again(diner: Diner, button: bool) -> None:
    shown = await diner.say("peanut rice please", *RICE)
    await diner.say("does it have peanut?", says("It does."))

    ticket = shown.one("preview")["confirmation_id"]
    placed = await (diner.press_order(ticket) if button else diner.say("place the order"))

    assert (placed.tools, placed.ending) == (["place_order"], "ordered")


async def test_an_allergen_the_ticket_lacks_changes_nothing(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.say("does it have peanut?", says("Peanut isn't listed for it."))

    assert (await diner.say("place the order")).tools == ["place_order"]


async def test_asking_for_an_allergen_locks_nothing(diner: Diner) -> None:
    shown = await diner.say("peanut rice please", *RICE)

    assert shown.failures == []
    assert (await diner.saved_chat())["limits"]["avoid"] == []
    assert "contains peanut" in shown.text
    assert (await diner.say("yes")).ending == "ordered"


async def test_pointing_out_an_allergen_never_adds_a_third_yes(diner: Diner) -> None:
    shown = await diner.say(
        "peanut rice for three", calls(add(LEMON_RICE, 3)), calls(preview("Three."))
    )
    assert "contains peanut" in shown.text

    assert "over your ₹500 budget" in (await diner.say("yes")).text
    assert (await diner.say("yes")).ending == "ordered"


async def test_the_button_needs_no_box_for_a_named_allergen(diner: Diner) -> None:
    shown = await diner.say("peanut rice please", *RICE)

    placed = await diner.press_order(shown.one("preview")["confirmation_id"])

    assert placed.ending == "ordered"


async def test_a_dish_without_the_named_allergen_says_nothing(diner: Diner) -> None:
    await diner.say("peanuts make my kid ill", says("Noted."))

    shown = await order_dosa(diner)

    assert shown.one("preview")["mentioned_allergens"] == []
    assert "you mentioned" not in shown.text


@pytest.mark.parametrize("claim", ["Peanut-free rice.", "It has no peanut.", "Safe to eat."])
async def test_genie_cannot_deny_an_allergen_on_the_ticket(diner: Diner, claim: str) -> None:
    shown = await diner.say("peanut?", calls(add(LEMON_RICE)), calls(preview(claim)))

    assert claim not in shown.text
    assert "contains peanut" in shown.text


async def test_exactly_two_thousand_is_not_above_it(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    async with sit_down(genie_server, model, budget=5000) as diner:
        assert (await order_dosa(diner, quantity=5)).one("preview")["needs"] == []
        assert (await diner.say("yes")).ending == "ordered"


async def test_talking_between_the_two_yeses_starts_over(diner: Diner) -> None:
    await order_dosa(diner, quantity=2)
    await diner.say("yes")
    await diner.say("how long will it take?", says("About half an hour."))

    again = await diner.say("place the order")

    assert again.ending == "awaiting_yes"
    assert "over your ₹500 budget" in again.text
    assert await diner.latest_order() is None
    assert (await diner.say("ok")).ending == "ordered"


async def test_a_new_preview_needs_its_own_two_yeses(diner: Diner) -> None:
    await order_dosa(diner, quantity=2)
    await diner.say("yes")
    await diner.say(
        "make it three",
        calls(("update_cart_item", {"dish_id": DOSA, "quantity": 3})),
        calls(preview()),
    )

    assert (await diner.say("yes")).ending == "awaiting_yes"
    assert await diner.latest_order() is None


async def test_an_expired_yes_shows_a_new_ticket_and_asks_again(diner: Diner) -> None:
    first = await order_dosa(diner)
    diner.server.clock.ahead = timedelta(minutes=6)

    late = await diner.say("yes")

    assert (late.tools, late.ending) == (["preview_order"], "awaiting_yes")
    assert late.text.startswith("That ticket ran out of time")
    assert late.one("preview")["confirmation_id"] != first.one("preview")["confirmation_id"]
    assert await diner.latest_order() is None
    assert (await diner.say("yes")).ending == "ordered"


async def test_an_expired_second_yes_asks_both_questions_again(diner: Diner) -> None:
    await order_dosa(diner, quantity=2)
    await diner.say("yes")
    diner.server.clock.ahead = timedelta(minutes=6)

    assert (await diner.say("yes")).tools == ["preview_order"]
    assert "over your ₹500 budget" in (await diner.say("yes")).text
    assert (await diner.say("yes")).ending == "ordered"


async def test_a_yes_to_a_cart_changed_elsewhere_asks_again(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.http.post("/api/cart/items", json={"dish_id": IDLI})

    stale = await diner.say("yes")

    assert (stale.tools, stale.failures) == (
        ["place_order", "preview_order"],
        ["CONFIRMATION_STALE"],
    )
    assert stale.one("preview")["total"] == 629
    assert stale.ending == "awaiting_yes"
    assert await diner.latest_order() is None


async def test_a_yes_to_an_emptied_cart_orders_nothing(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.http.put(f"/api/cart/items/{DOSA}", json={"quantity": 0})

    answer = await diner.say("yes")

    assert answer.ending == "answered"
    assert answer.text == "Your cart is empty, so there's nothing to order. What would you like?"


async def test_a_ticket_ordered_elsewhere_is_not_ordered_twice(diner: Diner) -> None:
    shown = await order_dosa(diner)
    async with connect(diner.server, token=diner.token) as assistant:
        placed = await assistant.call(
            "place_order", confirmation_id=shown.one("preview")["confirmation_id"]
        )

    answer = await diner.say("yes")

    assert answer.failures == ["CONFIRMATION_USED"]
    assert placed["order_id"] in answer.text


async def test_the_button_places_the_order_without_the_model(diner: Diner) -> None:
    shown = await order_dosa(diner)
    asked = len(diner.model.requests)

    placed = await diner.press_order(shown.one("preview")["confirmation_id"])

    assert placed.names == ["tool_call", "tool_result", "order", "text", "done"]
    assert len(diner.model.requests) == asked
    texts = [message["text"] for message in (await diner.saved_chat())["messages"]]
    assert texts[-2:] == ["Pressed Place order on the ticket.", placed.text]


async def test_the_button_needs_every_box_ticked(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    async with sit_down(genie_server, model, allergens=["sesame"]) as diner:
        shown = await order_dosa(diner, quantity=2)
        ticket = shown.one("preview")["confirmation_id"]

        partly = await diner.press_order(ticket, "OVER_BUDGET")
        assert partly.ending == "awaiting_yes"
        assert "sesame" in partly.text
        assert "budget" not in partly.text
        assert await diner.latest_order() is None

        fully = await diner.press_order(ticket, "OVER_BUDGET", "UNVERIFIED_ALLERGENS")
        assert fully.ending == "ordered"


async def test_the_button_on_an_old_ticket_shows_a_new_one(diner: Diner) -> None:
    old = await order_dosa(diner)
    await diner.say(
        "make it two",
        calls(("update_cart_item", {"dish_id": DOSA, "quantity": 2})),
        calls(preview()),
    )

    answer = await diner.press_order(old.one("preview")["confirmation_id"], "OVER_BUDGET")

    assert (answer.tools, answer.ending) == (["preview_order"], "awaiting_yes")
    assert await diner.latest_order() is None


async def test_the_button_on_an_expired_ticket_shows_a_new_one(diner: Diner) -> None:
    shown = await order_dosa(diner)
    diner.server.clock.ahead = timedelta(minutes=6)

    answer = await diner.press_order(shown.one("preview")["confirmation_id"])

    assert (answer.tools, answer.ending) == (["preview_order"], "awaiting_yes")
    assert await diner.latest_order() is None


async def test_leaving_while_the_order_is_placed_does_not_lose_it(
    diner: Diner, monkeypatch: pytest.MonkeyPatch
) -> None:
    await order_dosa(diner)
    placing, call = asyncio.Event(), Shop.call

    async def slowly(shop: Shop, tool: str, **arguments: Any) -> dict[str, Any]:
        if tool == "place_order":
            placing.set()
            await asyncio.sleep(0.3)
        return await call(shop, tool, **arguments)

    monkeypatch.setattr(Shop, "call", slowly)
    request = asyncio.create_task(diner.say("yes"))
    await placing.wait()
    request.cancel()
    await asyncio.sleep(0.6)

    order = await diner.latest_order()
    assert order is not None
    assert order["order_id"] in (await diner.saved_chat())["messages"][-1]["text"]


@pytest.mark.parametrize("message", ["yes", "where is it?", "don't cancel it"])
async def test_the_model_cannot_cancel_unasked(diner: Diner, message: str) -> None:
    await order_dosa(diner)
    order_id = (await diner.say("yes")).one("order")["order_id"]
    cancel: Step = calls(("cancel_order", {"order_id": order_id}))

    answer = await diner.say(message, cancel, says("It's on its way."))

    assert answer.failures == ["CANCEL_NOT_ASKED"]
    order = await diner.latest_order()
    assert order is not None and order["status"] == "PLACED"


async def test_the_user_can_cancel(diner: Diner) -> None:
    await order_dosa(diner)
    order_id = (await diner.say("yes")).one("order")["order_id"]

    await diner.say(
        "please cancel my order",
        calls(("cancel_order", {"order_id": order_id})),
        says("Cancelled."),
    )

    order = await diner.latest_order()
    assert order is not None and order["status"] == "CANCELLED"


# The profile page is open to the user while a ticket waits.
SESAME = {"allergens": ["sesame"]}


@pytest.mark.parametrize(
    "change",
    [
        {"diet": "veg"},
        {"allergens": ["peanut"]},
        SESAME,
        {"budget": 200},
        {"budget": 5000},
        {"address": "12 Church Street"},
    ],
    ids=["diet", "tagged allergen", "sesame", "lower budget", "higher budget", "address"],
)
@pytest.mark.parametrize("by_button", [True, False], ids=["button", "yes"])
async def test_a_profile_change_makes_a_waiting_ticket_ask_again(
    diner: Diner, change: dict[str, Any], by_button: bool
) -> None:
    ticket = (await order_dosa(diner)).one("preview")["confirmation_id"]
    await diner.change_profile(**change)

    answer = await (diner.press_order(ticket) if by_button else diner.say("yes"))

    assert (answer.tools, answer.ending) == (["preview_order"], "awaiting_yes")
    assert answer.text.startswith("Your profile changed since that ticket")
    assert answer.one("preview")["confirmation_id"] != ticket
    assert await diner.latest_order() is None


async def test_sesame_added_after_the_ticket_has_to_be_accepted(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.change_profile(**SESAME)

    renewed = (await diner.say("yes")).one("preview")

    assert [need["id"] for need in renewed["needs"]] == ["UNVERIFIED_ALLERGENS"]
    [stamp] = renewed["stamps"]
    assert (stamp["label"], stamp["confirmed"]) == ("No sesame", False)

    unticked = await diner.press_order(renewed["confirmation_id"])
    assert "sesame" in unticked.text
    assert await diner.latest_order() is None

    ticked = await diner.press_order(renewed["confirmation_id"], "UNVERIFIED_ALLERGENS")
    assert ticked.ending == "ordered"


async def test_a_budget_lowered_after_the_ticket_has_to_be_accepted(diner: Diner) -> None:
    await order_dosa(diner)
    await diner.change_profile(budget=200)

    renewed = (await diner.say("yes")).one("preview")

    [need] = renewed["needs"]
    assert need == {"id": "OVER_BUDGET", "text": "I'm fine with ₹343, which is over my ₹200 budget"}
    assert (await diner.press_order(renewed["confirmation_id"])).ending == "awaiting_yes"
    assert await diner.latest_order() is None
    placed = await diner.press_order(renewed["confirmation_id"], "OVER_BUDGET")
    assert placed.ending == "ordered"


async def test_moving_city_with_a_waiting_ticket_orders_nothing(diner: Diner) -> None:
    ticket = (await order_dosa(diner)).one("preview")["confirmation_id"]
    await diner.change_profile(city="Delhi", address="Barakhamba Road")

    answer = await diner.press_order(ticket)

    assert answer.failures == ["OUT_OF_DELIVERY_AREA"]
    assert await diner.latest_order() is None


async def test_a_profile_changed_while_genie_works_is_on_the_ticket(diner: Diner) -> None:
    thinking = asyncio.Event()
    asking = asyncio.create_task(
        diner.say("a dosa please", calls(add()), calls(preview(), wait_for=thinking))
    )
    while len(diner.model.requests) < 2:  # noqa: ASYNC110 - the script has no event for this
        await asyncio.sleep(0.01)
    await diner.change_profile(budget=200)
    thinking.set()

    [need] = (await asking).one("preview")["needs"]

    assert need["text"].endswith("which is over my ₹200 budget")


async def test_a_new_name_leaves_the_ticket_alone(diner: Diner) -> None:
    ticket = (await order_dosa(diner)).one("preview")["confirmation_id"]
    await diner.change_profile(name="Asha")
    assert (await diner.press_order(ticket)).ending == "ordered"


async def test_a_ticket_saved_before_profiles_were_kept_asks_again(
    diner: Diner, engine: Engine
) -> None:
    await order_dosa(diner)
    with engine.begin() as database:
        database.execute(
            text("UPDATE conversations SET pending = pending #- '{order,profile}' WHERE id = :id"),
            {"id": diner.chat_id},
        )
    assert (await diner.say("yes")).tools == ["preview_order"]


@pytest.mark.parametrize("minutes", [0, 6], ids=["still good", "expired"])
async def test_a_fresh_ticket_never_orders(diner: Diner, minutes: int) -> None:
    old = (await order_dosa(diner)).one("preview")
    asked = len(diner.model.requests)
    diner.server.clock.ahead = timedelta(minutes=minutes)

    fresh = await diner.renew_ticket()

    assert (fresh.tools, fresh.ending) == (["preview_order"], "awaiting_yes")
    assert fresh.text.startswith("Here's a fresh ticket. 1 Mysore Masala Dosa")
    assert fresh.one("preview")["confirmation_id"] != old["confirmation_id"]
    assert await diner.latest_order() is None
    assert len(diner.model.requests) == asked

    placed = await diner.press_order(fresh.one("preview")["confirmation_id"])
    assert placed.ending == "ordered"


async def test_a_fresh_ticket_for_an_empty_cart_says_so(diner: Diner) -> None:
    answer = await diner.renew_ticket()
    assert (answer.ending, answer.failures) == ("answered", ["CART_EMPTY"])
    assert answer.text.startswith("Your cart is empty")
