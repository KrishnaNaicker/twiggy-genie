"""Claude's wrapper, tested against canned API responses."""

import json
from typing import Any

import httpx2
import pytest
from anthropic import DefaultAsyncHttpxClient
from pydantic import SecretStr

from app.agent.model import PRICES, Claude, ModelUnavailable, Reply, Usage, estimate_usage

START: dict[str, Any] = {
    "type": "message_start",
    "message": {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-6",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {
            "input_tokens": 3,
            "cache_creation_input_tokens": 40,
            "cache_read_input_tokens": 500,
            "output_tokens": 1,
        },
    },
}
END: list[dict[str, Any]] = [
    {
        "type": "message_delta",
        "delta": {"stop_reason": "tool_use", "stop_sequence": None},
        "usage": {"output_tokens": 9},
    },
    {"type": "message_stop"},
]


def block(index: int, start: dict[str, Any], delta: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"type": "content_block_start", "index": index, "content_block": start},
        {"type": "content_block_delta", "index": index, "delta": delta},
        {"type": "content_block_stop", "index": index},
    ]


THINKING = block(
    0,
    {"type": "thinking", "thinking": "", "signature": ""},
    {"type": "signature_delta", "signature": "signed"},
)
TEXT = block(1, {"type": "text", "text": ""}, {"type": "text_delta", "text": "Looking"})
TOOL = block(
    2,
    {"type": "tool_use", "id": "toolu_1", "name": "get_menu", "input": {}},
    {"type": "input_json_delta", "partial_json": '{"restaurant_id": "R001"}'},
)


class Api:
    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self.body = body
        self.requests: list[dict[str, Any]] = []

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content))
        kind = "text/event-stream" if self.status == 200 else "application/json"
        return httpx2.Response(self.status, headers={"content-type": kind}, text=self.body)


def stream(*events: dict[str, Any]) -> Api:
    lines = [f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events]
    return Api(200, "".join(lines))


async def ask(
    api: Api,
    heard: list[str],
    *,
    may_use_tools: bool = True,
    prompts: list[Usage] | None = None,
) -> Reply:
    claude = Claude(
        SecretStr("test-key"),
        model="claude-sonnet-5-6",
        effort="medium",
        max_tokens=100,
        timeout_seconds=5,
        http_client=DefaultAsyncHttpxClient(transport=httpx2.MockTransport(api.answer)),
    )
    return await claude.reply(
        system="Be Genie.",
        tools=[],
        messages=[{"role": "user", "content": "hi"}],
        may_use_tools=may_use_tools,
        on_input=(prompts if prompts is not None else []).append,
        on_text=heard.append,
    )


async def test_a_reply_keeps_every_block_as_it_came() -> None:
    heard: list[str] = []

    reply = await ask(stream(START, *THINKING, *TEXT, *TOOL, *END), heard)

    assert heard == ["Looking"]
    assert reply.content == [
        {"type": "thinking", "thinking": "", "signature": "signed"},
        {"type": "text", "text": "Looking"},
        {
            "type": "tool_use",
            "id": "toolu_1",
            "name": "get_menu",
            "input": {"restaurant_id": "R001"},
        },
    ]
    assert reply.stop_reason == "tool_use"
    assert reply.usage == Usage(input=3, cache_write=40, cache_read=500, output=9)


async def test_the_prompt_and_the_chat_are_cached() -> None:
    api = stream(START, *THINKING, *TEXT, *END)

    await ask(api, [], may_use_tools=False)

    [request] = api.requests
    assert request["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert request["cache_control"] == {"type": "ephemeral"}
    assert request["tool_choice"] == {"type": "none"}


async def test_a_refused_request_costs_nothing() -> None:
    body = {"type": "error", "error": {"type": "invalid_request_error", "message": "no"}}

    with pytest.raises(ModelUnavailable) as failure:
        await ask(Api(400, json.dumps(body)), [])

    assert not failure.value.charged


@pytest.mark.parametrize(
    "events",
    [
        [
            START,
            *THINKING,
            *TEXT,
            {"type": "error", "error": {"type": "overloaded_error", "message": "busy"}},
        ],
        [START, *THINKING, *TEXT[:2]],
    ],
)
async def test_a_reply_that_breaks_off_may_have_cost_something(
    events: list[dict[str, Any]],
) -> None:
    with pytest.raises(ModelUnavailable) as failure:
        await ask(stream(*events), [])

    assert failure.value.charged


async def test_the_prompts_cost_is_known_even_if_the_reply_breaks_off() -> None:
    prompts: list[Usage] = []

    with pytest.raises(ModelUnavailable):
        await ask(stream(START, *THINKING), [], prompts=prompts)

    assert prompts == [Usage(input=3, cache_write=40, cache_read=500, output=1)]


def test_an_unfinished_reply_is_estimated_from_what_is_known() -> None:
    prompt = Usage(input=3, cache_write=40, cache_read=500, output=1)

    started = estimate_usage(sent_before="x" * 9000, new="n" * 300, heard="y" * 300, known=prompt)
    unstarted = estimate_usage(sent_before="x" * 9000, new="n" * 300, heard="", known=None)

    assert started == Usage(input=3, cache_write=40, cache_read=500, output=150 + 100)
    assert unstarted == Usage(cache_write=100, cache_read=3000, output=150)


def test_cost_uses_every_kind_of_token() -> None:
    million = 1_000_000

    cost = Usage(million, million, million, million).cost(PRICES["claude-sonnet-5-6"])

    assert cost == pytest.approx(2 + 2.5 + 0.1 + 10)
