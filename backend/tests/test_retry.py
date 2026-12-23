"""Trying a cut-off message again. The model here repeats itself, so only code can stop doubles."""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

import pytest

from app.agent.redo import Attempt, Redo
from tests.genie_chat import Diner, ScriptedModel, Step, calls, preview, says, sit_down
from tests.live_server import LiveServer

CHAAT_CORNER = "R045"
PANI_PURI = "D1116"  # Pani Puri (Combo), ₹136
LARGE_PANI_PURI = "D1124"
PAV_BHAJI = "D1121"


@pytest.fixture
async def eater(genie_server: LiveServer, model: ScriptedModel) -> AsyncIterator[Diner]:
    """Someone in Delhi with no price limit that could stop a double by chance."""
    async with sit_down(genie_server, model, city="Delhi", budget=100_000) as diner:
        yield diner


def add(dish_id: str, quantity: Any = 1, **extra: Any) -> tuple[str, dict[str, Any]]:
    wanted = {"dish_id": dish_id, "restaurant_id": CHAAT_CORNER, "quantity": quantity}
    return "add_to_cart", wanted | extra


def set_to(dish_id: str, quantity: int) -> tuple[str, dict[str, Any]]:
    return "update_cart_item", {"dish_id": dish_id, "quantity": quantity}


async def cut_off(eater: Diner, text: str, *steps: Step, retry: bool = False) -> None:
    """Send a message and leave once the model has done these steps and is thinking again."""
    held = says("never sent", wait_for=asyncio.Event())
    asked = len(eater.model.requests) + len(steps) + 1
    request = asyncio.create_task(eater.say(text, *steps, held, retry=retry))
    async with asyncio.timeout(5):
        while len(eater.model.requests) < asked:  # noqa: ASYNC110 - the script has no event for this
            await asyncio.sleep(0.01)
    request.cancel()
    async with asyncio.timeout(5):
        while eater.server.app.state.genie.running:  # noqa: ASYNC110
            await asyncio.sleep(0.01)


async def in_cart(eater: Diner) -> dict[str, int]:
    lines = (await eater.http.get("/api/cart")).json()["lines"]
    return {line["dish_id"]: line["quantity"] for line in lines}


async def test_a_retry_does_not_add_the_pani_puri_again(eater: Diner) -> None:
    await cut_off(eater, "add pani puri", calls(add(PANI_PURI)))
    assert await in_cart(eater) == {PANI_PURI: 1}

    answer = await eater.say(
        "add pani puri", calls(add(PANI_PURI)), calls(preview("Here it is.")), retry=True
    )

    assert await in_cart(eater) == {PANI_PURI: 1}
    assert answer.one("preview")["total"] == 136
    assert answer.all("tool_result")[0]["summary"] == "Pani Puri (Combo) was already added"


async def test_the_model_is_told_what_the_first_try_did(eater: Diner) -> None:
    await cut_off(eater, "add pani puri", calls(add(PANI_PURI)))
    await eater.say("add pani puri", calls(preview()), retry=True)

    state = json.dumps(eater.model.requests[-1].messages[-1])
    assert "That try already added 1 Pani Puri (Combo). Don't do it again." in state


async def test_a_retry_after_an_error_is_safe_too(eater: Diner) -> None:
    failed = await eater.say("add pani puri", calls(add(PANI_PURI)), says("Oh", fails=True))
    assert failed.ending == "MODEL_UNAVAILABLE"
    await eater.say("add pani puri", calls(add(PANI_PURI)), calls(preview()), retry=True)
    assert await in_cart(eater) == {PANI_PURI: 1}


async def test_many_cut_off_tries_still_add_it_once(eater: Diner) -> None:
    await cut_off(eater, "add pani puri", calls(add(PANI_PURI)))
    for _ in range(2):
        await cut_off(eater, "add pani puri", calls(add(PANI_PURI)), retry=True)
    await eater.say("add pani puri", calls(add(PANI_PURI)), calls(preview()), retry=True)
    assert await in_cart(eater) == {PANI_PURI: 1}


async def test_a_retry_does_what_was_still_missing(eater: Diner) -> None:
    text = "two pani puri and a pav bhaji"
    await cut_off(eater, text, calls(add(PANI_PURI)))

    await eater.say(text, calls(add(PANI_PURI, 2), add(PAV_BHAJI)), calls(preview()), retry=True)

    assert await in_cart(eater) == {PANI_PURI: 2, PAV_BHAJI: 1}


async def test_a_retry_that_picks_another_size_is_stopped_once(eater: Diner) -> None:
    await cut_off(eater, "add pani puri", calls(add(PANI_PURI)))
    answer = await eater.say(
        "add pani puri", calls(add(LARGE_PANI_PURI)), calls(preview()), retry=True
    )
    assert answer.failures == ["ALREADY_ADDED"]
    assert await in_cart(eater) == {PANI_PURI: 1}


async def test_both_sizes_are_possible_when_the_user_wants_both(eater: Diner) -> None:
    text = "a combo and a large pani puri"
    await cut_off(eater, text, calls(add(PANI_PURI)))
    await eater.say(
        text, calls(add(LARGE_PANI_PURI)), calls(add(LARGE_PANI_PURI)), calls(preview()), retry=True
    )
    assert await in_cart(eater) == {PANI_PURI: 1, LARGE_PANI_PURI: 1}


@pytest.mark.parametrize("text", ["add one more", "another one please"])
async def test_a_retry_of_one_more_adds_only_one(eater: Diner, text: str) -> None:
    await eater.say("add pani puri", calls(add(PANI_PURI)), calls(preview()))
    await cut_off(eater, text, calls(set_to(PANI_PURI, 2)))

    # The model counts up from the cart it sees, which has the extra one in it.
    await eater.say(text, calls(set_to(PANI_PURI, 3)), calls(preview()), retry=True)

    assert await in_cart(eater) == {PANI_PURI: 2}


async def test_a_retry_of_one_less_removes_only_one(eater: Diner) -> None:
    await eater.say("three pani puri", calls(add(PANI_PURI, 3)), calls(preview()))
    await cut_off(eater, "one less", calls(set_to(PANI_PURI, 2)))
    await eater.say("one less", calls(set_to(PANI_PURI, 1)), calls(preview()), retry=True)
    assert await in_cart(eater) == {PANI_PURI: 2}


async def test_a_retried_swap_is_finished_and_not_repeated(eater: Diner) -> None:
    await eater.say("a pav bhaji", calls(add(PAV_BHAJI)), calls(preview()))
    text = "swap it for pani puri"
    await cut_off(eater, text, calls(set_to(PAV_BHAJI, 0)))

    answer = await eater.say(
        text, calls(set_to(PAV_BHAJI, 0)), calls(add(PANI_PURI)), calls(preview()), retry=True
    )

    assert answer.failures == []
    assert await in_cart(eater) == {PANI_PURI: 1}


async def test_a_change_whose_answer_got_lost_counts_as_done(eater: Diner) -> None:
    """The shop saved the dish, but Genie was stopped before it heard so."""
    await cut_off(eater, "add pani puri")
    body = {"dish_id": PANI_PURI, "restaurant_id": CHAAT_CORNER}
    assert (await eater.http.post("/api/cart/items", json=body)).status_code == 200
    await eater.say("add pani puri", calls(add(PANI_PURI)), calls(preview()), retry=True)
    assert await in_cart(eater) == {PANI_PURI: 1}


@pytest.mark.parametrize("finished", [True, False], ids=["answered", "cut off"])
@pytest.mark.parametrize(
    ("text", "change", "expected"),
    [("make it two", set_to(PANI_PURI, 2), 2), ("add one more", add(PANI_PURI), 2)],
    ids=["make it two", "add one more"],
)
async def test_new_messages_still_change_the_cart(
    eater: Diner, finished: bool, text: str, change: Any, expected: int
) -> None:
    if finished:
        await eater.say("add pani puri", calls(add(PANI_PURI)), calls(preview()))
    else:
        await cut_off(eater, "add pani puri", calls(add(PANI_PURI)))

    await eater.say(text, calls(change), calls(preview()))

    assert await in_cart(eater) == {PANI_PURI: expected}


async def test_the_same_words_as_a_new_message_really_add_another(eater: Diner) -> None:
    for retry in (False, False, True):
        # The last one says it's a retry, but the message before it was answered.
        await eater.say("add one more", calls(add(PANI_PURI)), calls(preview()), retry=retry)
    assert await in_cart(eater) == {PANI_PURI: 3}


async def test_another_message_is_never_taken_for_the_retry(eater: Diner) -> None:
    await cut_off(eater, "add pani puri", calls(add(PANI_PURI)))
    await eater.say("and one more", calls(add(PANI_PURI)), calls(preview()), retry=True)
    assert await in_cart(eater) == {PANI_PURI: 2}


@pytest.mark.parametrize(
    ("message", "current", "wanted", "repeats"),
    [
        ("add one more", 2, 3, True),
        ("make it three", 2, 3, False),
        ("make it 3", 2, 3, False),
        ("add one more", 2, 4, False),
        ("add one more", 2, 1, False),
    ],
)
def test_only_a_repeated_step_is_held_back(
    message: str, current: int, wanted: int, repeats: bool
) -> None:
    line = {"dish_id": PANI_PURI, "name": "Pani Puri", "quantity": current}
    before = [line | {"quantity": 1}]
    redo = Redo(Attempt.model_validate({"message": message, "before": before}), {"lines": [line]})
    assert redo.already_set(PANI_PURI, current=current, wanted=wanted) is repeats
