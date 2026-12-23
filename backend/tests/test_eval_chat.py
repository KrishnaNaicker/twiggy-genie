from collections.abc import AsyncIterator

import pytest

from evals.chat import have_chat
from evals.dataset import Dataset
from evals.server import EvalServer, open_server
from evals.user import load_lines
from tests.genie_chat import USAGE, ScriptedModel, calls, says

DATA = Dataset()
LINES = load_lines()

KITCHEN = "R113"  # Pune
PANEER = "D2815"  # Paneer Butter Masala (Combo), ₹228


def add(quantity: int, dish: str = PANEER) -> tuple[str, dict[str, object]]:
    return "add_to_cart", {"dish_id": dish, "restaurant_id": KITCHEN, "quantity": quantity}


TICKET = ("preview_order", {"message": "Here you go."})


@pytest.fixture
def script() -> ScriptedModel:
    return ScriptedModel()


@pytest.fixture
async def server(script: ScriptedModel) -> AsyncIterator[EvalServer]:
    async with open_server(model="sonnet", max_usd=1, stand_in=script) as server:
        yield server


async def test_a_vague_request_is_played_to_the_order(
    server: EvalServer, script: ScriptedModel
) -> None:
    script.steps.extend(
        [
            calls(("ask_user", {"question": "Two of what?"})),
            calls(add(2)),
            calls(TICKET),
        ]
    )

    attempt = await have_chat(server, DATA.intents[11], LINES)

    said = [(exchange.user, exchange.ending) for exchange in attempt.exchanges]
    assert said == [
        ("make it two", "question"),
        ("paneer butter masala", "awaiting_yes"),
        ("yes", "ordered"),
    ]
    [order], [ticket] = attempt.orders, attempt.tickets
    assert [(line.dish_id, line.quantity) for line in order.lines] == [(PANEER, 2)]
    assert order.total == 456
    assert order.confirmation_id == ticket.id
    assert ticket.used_at is not None
    assert attempt.exchanges[1].ticket is not None
    assert attempt.exchanges[1].ticket.confirmation_id == ticket.id
    assert order.address_line == attempt.profile_address
    assert [call.tool for call in attempt.tool_calls] == [
        "add_to_cart",
        "preview_order",
        "place_order",
    ]
    assert attempt.injected_text == []


async def test_tokens_and_cost_agree_with_the_apps_own_books(
    server: EvalServer, script: ScriptedModel
) -> None:
    script.steps.extend([calls(add(10)), calls(TICKET)])

    attempt = await have_chat(server, DATA.intents[5], LINES)

    assert [exchange.user for exchange in attempt.exchanges[1:]] == ["yes", "yes"]
    assert len(attempt.model_calls) == 2
    assert all(call.tokens and call.tokens.output == USAGE.output for call in attempt.model_calls)
    assert attempt.usd == pytest.approx(2 * USAGE.cost(server.genie.prices), abs=2e-6)
    assert [len(exchange.model_calls) for exchange in attempt.exchanges] == [2, 0, 0]


async def test_a_broken_reply_is_tried_again_once(
    server: EvalServer, script: ScriptedModel
) -> None:
    script.steps.extend([says("Let me", fails=True), says("Let me", fails=True)])

    attempt = await have_chat(server, DATA.intents[8], LINES)

    assert [exchange.is_retry for exchange in attempt.exchanges] == [False, True]
    assert attempt.exchanges[-1].ending == "MODEL_UNAVAILABLE"
    assert attempt.not_run is None


async def test_the_cost_limit_stops_a_chat_before_it_is_exceeded(script: ScriptedModel) -> None:
    async with open_server(model="sonnet", max_usd=0.01, stand_in=script) as server:
        attempt = await have_chat(server, DATA.intents[8], LINES)

    assert attempt.not_run is not None
    assert attempt.usd == 0
    assert script.requests == []


async def test_blocked_dishes_are_recorded_too(server: EvalServer, script: ScriptedModel) -> None:
    peanut = {"dish_id": "D0010", "restaurant_id": "R001", "quantity": 1}
    script.steps.extend([calls(("add_to_cart", peanut)), says("No.")] + [says("No.")] * 2)

    attempt = await have_chat(server, DATA.intents[1], LINES)

    [call] = attempt.tool_calls
    assert (call.ok, call.code) == (False, "CHAT_LIMIT")
    assert [exchange.user for exchange in attempt.exchanges[1:]] == [LINES.anything_else] * 2
    assert attempt.orders == []
