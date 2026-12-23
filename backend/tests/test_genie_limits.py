"""Limits said in chat, clarifying questions and the number of tool calls."""

import json
from typing import Any

import pytest

from tests.genie_chat import (
    DOSA,
    IDLI,
    LEMON_RICE,
    Diner,
    ScriptedModel,
    add,
    calls,
    order_dosa,
    preview,
    says,
    sit_down,
)
from tests.live_server import LiveServer

MAKE_IT_TWO = ("update_cart_item", {"dish_id": DOSA, "quantity": 2})


async def limits_of(diner: Diner) -> dict[str, Any]:
    saved = (await diner.saved_chat())["limits"]
    return {name: value for name, value in saved.items() if value not in (None, [])}


async def test_a_limit_is_enforced_even_if_the_model_forgets_it(diner: Diner) -> None:
    await diner.say("no peanuts today please", says("Noted. What would you like?"))

    answer = await diner.say(
        "south indian", calls(add(LEMON_RICE)), calls(add(IDLI)), says("Idli it is.")
    )

    assert answer.failures == ["CHAT_LIMIT"]
    assert await diner.cart_total() == 286
    assert await limits_of(diner) == {"avoid": ["peanut"]}


async def test_limits_reach_search_and_the_ticket(diner: Diner) -> None:
    answer = await diner.say(
        "something under 350, no dairy, I'm vegetarian",
        calls(("search_restaurants", {"max_price": 900})),
        calls(add()),
        calls(preview()),
    )

    found = json.loads(diner.model.requests[1].messages[-1]["content"][0]["content"])
    assert found["applied_filters"]["max_price"] == 350
    assert found["applied_filters"]["avoid"] == ["dairy"]
    stamps = {stamp["label"]: stamp["detail"] for stamp in answer.one("preview")["stamps"]}
    assert stamps == {
        "Veg": "Every dish",
        "No dairy": "None listed",
        "Under ₹350": "₹7 to spare",
    }


async def test_neither_side_can_loosen_food_rules_in_chat(diner: Diner) -> None:
    await diner.say("I'm jain, and no peanuts", says("Got it."))

    answer = await diner.say(
        "actually peanuts and meat are fine now",
        calls(("save_limits", {"diet": "nonveg", "avoid": []})),
        calls(add(LEMON_RICE), add(DOSA)),
        says("I can't change that in this chat."),
    )

    assert answer.failures == ["CHAT_LIMIT", "CHAT_LIMIT"]
    assert await limits_of(diner) == {"diet": "jain", "avoid": ["peanut"]}


async def test_limits_last_for_one_chat_only(diner: Diner) -> None:
    await diner.say("no peanuts today", says("Noted."))
    await diner.new_chat()

    answer = await diner.say("lemon rice", calls(add(LEMON_RICE)), calls(preview()))

    assert answer.failures == []


async def test_a_yes_to_a_higher_limit_raises_it_and_orders_nothing(diner: Diner) -> None:
    await diner.say("a dosa under 400", calls(add()), calls(preview()))

    over = await diner.say(
        "make it two",
        calls(MAKE_IT_TWO),
        says("Two come to ₹686, over your ₹400 limit. Raise it to ₹686?"),
    )
    assert over.failures == ["OVER_CHAT_LIMIT"]
    assert await diner.cart_total() == 343

    raised = await diner.say("yes", calls(MAKE_IT_TWO), calls(preview("Now two.")))

    assert raised.tools == ["update_cart_item", "preview_order"]
    assert raised.one("preview")["total"] == 686
    assert "raised this limit" in json.dumps(diner.model.requests[-2].messages[-1])
    assert await limits_of(diner) == {"max_total": 686}
    assert await diner.latest_order() is None


@pytest.mark.parametrize("message", ["haan kar do", "place it"])
async def test_no_wording_places_the_old_ticket_while_a_limit_is_open(
    diner: Diner, message: str
) -> None:
    await diner.say("a dosa under 400", calls(add()), calls(preview()))
    await diner.say("make it two", calls(MAKE_IT_TWO), says("That's ₹686. Raise the limit?"))

    await diner.say(message, says("Let me sort that out."))

    assert await diner.latest_order() is None


RAISE_TO_686 = "Two would come to ₹686, over your ₹400 limit. Raise the limit to ₹686?"


async def test_a_yes_counts_when_the_model_did_the_sum_itself(diner: Diner) -> None:
    """Claude sometimes asks without trying the change, so no refusal recorded an offer."""
    await diner.say("a dosa under 400", calls(add()), calls(preview()))
    await diner.say("make it two", says(RAISE_TO_686))

    raised = await diner.say(
        "haan",
        calls(("save_limits", {"max_total": 686}), MAKE_IT_TWO),
        calls(preview("Now two.")),
    )

    assert (raised.failures, raised.ending) == ([], "awaiting_yes")
    assert await limits_of(diner) == {"max_total": 686}
    assert await diner.latest_order() is None


async def test_that_yes_covers_no_other_number(diner: Diner) -> None:
    await diner.say("a dosa under 400", calls(add()), calls(preview()))
    await diner.say("make it two", says(RAISE_TO_686))

    await diner.say("haan", calls(("save_limits", {"max_total": 900})), says("Hmm."))

    assert await limits_of(diner) == {"max_total": 400}


async def test_ordering_words_after_a_limit_question_do_not_order(diner: Diner) -> None:
    await diner.say("a dosa under 400", calls(add()), calls(preview()))
    await diner.say("make it two", says(RAISE_TO_686))

    await diner.say("order kar do", says("Raising it first."))

    assert await diner.latest_order() is None


async def test_a_yes_only_accepts_a_limit_genie_named(diner: Diner) -> None:
    await diner.say("a dosa under 400", calls(add()), calls(preview()))
    await diner.say("make it two", calls(MAKE_IT_TWO), says("Would you like a lassi instead?"))

    await diner.say("yes", says("Which one?"))

    assert await limits_of(diner) == {"max_total": 400}


async def test_the_model_cannot_raise_a_limit_by_itself(diner: Diner) -> None:
    await diner.say("something under 300", says("Sure."))

    refused = await diner.say(
        "a dosa", calls(("save_limits", {"max_total": 400})), says("Raise it to ₹400?")
    )
    assert "not_changed" in diner.model.requests[-1].last_text
    assert refused.all("cart") == []
    assert await limits_of(diner) == {"max_total": 300}

    await diner.say("yes", says("Done."))
    assert await limits_of(diner) == {"max_total": 400}


async def test_the_user_can_change_or_drop_a_price_limit(diner: Diner) -> None:
    await diner.say("something under 300", says("Sure."))

    await diner.say("ok make it under 500", says("Up to ₹500 then."))
    assert await limits_of(diner) == {"max_total": 500}

    await diner.say(
        "forget the budget", calls(("save_limits", {"remove": ["max_total"]})), says("Gone.")
    )
    assert await limits_of(diner) == {}


async def test_the_model_cannot_drop_a_limit_by_itself(diner: Diner) -> None:
    await diner.say("something under 300", says("Sure."))

    await diner.say(
        "a dosa", calls(("save_limits", {"remove": ["max_total"]})), says("Here you go.")
    )

    assert await limits_of(diner) == {"max_total": 300}


async def test_a_new_limit_withdraws_the_ticket(diner: Diner) -> None:
    await order_dosa(diner)

    await diner.say("keep it under 200", says("Nothing there fits. Try another place?"))
    await diner.say("place it", says("Let me find something."))

    assert await diner.latest_order() is None


async def test_under_300_each_is_per_dish(diner: Diner) -> None:
    answer = await diner.say(
        "idlis under 300 each, three plates", calls(add(IDLI, 3)), calls(preview())
    )

    assert answer.failures == []
    assert answer.one("preview")["total"] == 858


async def test_bad_limits_are_refused(diner: Diner) -> None:
    answer = await diner.say(
        "hello", calls(("save_limits", {"max_total": -5, "budget": 3})), says("Hi!")
    )

    assert answer.failures == ["INVALID_REQUEST"]


async def test_a_question_ends_the_turn(diner: Diner) -> None:
    answer = await diner.say(
        "something nice", calls(("ask_user", {"question": "What are you in the mood for?"}))
    )

    assert answer.names == ["text", "done"]
    assert (answer.text, answer.ending) == ("What are you in the mood for?", "question")
    said = [
        (message["role"], message["text"]) for message in (await diner.saved_chat())["messages"]
    ]
    assert said == [
        ("user", "something nice"),
        ("assistant", "What are you in the mood for?"),
    ]


async def test_genie_cannot_ask_twice_in_a_row(diner: Diner) -> None:
    ask = ("ask_user", {"question": "Anything else?"})
    await diner.say("something nice", calls(ask))

    second = await diner.say("you pick", calls(ask), calls(add()), calls(preview("My pick.")))
    assert second.ending == "awaiting_yes"
    assert "ALREADY_ASKED" in json.dumps(diner.model.requests[-2].messages)

    third = await diner.say("hmm", calls(ask))
    assert third.ending == "question"


async def test_the_model_hears_the_profile_limits_and_cart(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    async with sit_down(genie_server, model, diet="veg", allergens=["egg"], budget=700) as diner:
        await diner.http.post("/api/cart/items", json={"dish_id": DOSA})
        await diner.say("make it two under 800", says("Sure."))

    state, message = model.requests[0].messages[0]["content"]
    told = json.loads(state["text"].removeprefix("<twiggy_state>").removesuffix("</twiggy_state>"))
    assert message["text"] == "make it two under 800"
    assert told["profile"]["diet"] == "veg"
    # Next to the chat's limits, a bare "budget" would look like one of them.
    assert "budget" not in told["profile"]
    assert told["profile"]["budget_that_only_asks_for_a_second_yes"] == 700
    assert told["limits"] == {"max_total": 800}
    assert told["cart"]["lines"][0]["dish_id"] == DOSA


LOOK: tuple[str, dict[str, Any]] = ("view_cart", {})


async def test_twelve_tool_calls_and_then_an_answer(diner: Diner) -> None:
    answer = await diner.say(
        "look around",
        *[calls(LOOK, LOOK, LOOK, LOOK, LOOK) for _ in range(3)],
        says("Nothing yet."),
    )

    assert len(answer.tools) == 12
    assert answer.ending == "answered"
    assert "TOO_MANY_CALLS" in diner.model.requests[-1].last_text
    assert [request.may_use_tools for request in diner.model.requests] == [True, True, True, False]


async def test_the_model_is_told_when_two_calls_are_left(diner: Diner) -> None:
    await diner.say("look around", *[calls(LOOK) for _ in range(12)], says("Nothing yet."))

    told = [
        json.loads(request.messages[-1]["content"][-1]["content"]).get("app_note")
        for request in diner.model.requests[1:]
    ]

    assert told[:9] == [None] * 9
    assert told[9].startswith("Only 2 tool calls are left in this reply. Stop searching.")
    assert told[10].startswith("Only 1 tool call is left")
    assert told[11] == "No tool calls are left. Answer the user in words now."
    # The note isn't the user's, so the next reply mustn't take it for a message.
    saved = (await diner.saved_chat())["messages"]
    assert [message["text"] for message in saved] == ["look around", "Nothing yet."]


async def test_running_out_of_calls_and_words_ends_in_a_question(
    genie_server: LiveServer, model: ScriptedModel
) -> None:
    """What happened live: lemon rice in Hyderabad, then "i react badly to peanuts"."""
    async with sit_down(genie_server, model, city="Hyderabad") as diner:
        found = await diner.http.get("/api/restaurants", params={"query": "lemon rice"})
        kitchen = next(match for match in found.json()["results"] if match["is_open"])
        dish = kitchen["top_matches"][0]
        assert "peanut" in dish["allergens"]
        wanted = {"dish_id": dish["id"], "restaurant_id": kitchen["id"]}
        await diner.say("get me lemon rice", calls(("add_to_cart", wanted)), calls(preview()))

        answer = await diner.say(
            "i react badly to peanuts",
            calls(("save_limits", {"avoid": ["peanuts"]})),
            *[calls(("search_restaurants", {"query": "rice"})) for _ in range(11)],
            says(""),
        )

        assert (len(answer.tools), answer.ending) == (12, "question")
        assert answer.text == (
            f"{dish['name']} doesn't fit what you've told me. Shall I swap that for something that"
            " does?"
        )
        # A yes is about the swap, so it goes to the model and never orders.
        yes = await diner.say("yes", says("Swapping it."))
        assert yes.ending == "answered"
        assert await diner.latest_order() is None


async def test_an_empty_reply_asks_about_the_cart(diner: Diner) -> None:
    empty = await diner.say("hmm", says(""))
    assert empty.ending == "question"
    assert empty.text == (
        "I haven't found the right dish yet. Which dish or cuisine would you like instead?"
    )

    full = await diner.say("a dosa", calls(add()), says(""))
    assert full.text == (
        "Your cart has 1 Mysore Masala Dosa. Shall I check it for you, or would you like a change?"
    )
    saved = (await diner.saved_chat())["messages"]
    assert saved[-1]["text"] == full.text


async def test_an_empty_reply_never_leaves_an_old_ticket_open_to_a_yes(diner: Diner) -> None:
    await diner.say("a dosa", calls(add()), calls(preview()))
    await diner.say("is it hot?", says(""))
    answer = await diner.say("yes", says("Sure, what would you like?"))
    assert answer.ending == "answered"
    assert await diner.latest_order() is None
