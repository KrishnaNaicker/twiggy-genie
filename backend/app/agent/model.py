"""One streamed call to Claude, with its cost."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, NamedTuple, Protocol

import anthropic
from pydantic import SecretStr


class Prices(NamedTuple):
    """US dollars per million tokens."""

    input: float
    cache_write: float
    cache_read: float
    output: float


# From https://platform.claude.com/docs/en/about-claude/pricing on 23 Dec 2026.
PRICES = {
    "claude-sonnet-5-6": Prices(input=2, cache_write=2.5, cache_read=0.1, output=10),
    "claude-haiku-5-5": Prices(input=0.1, cache_write=0.125, cache_read=0.01, output=0.5),
}


CHARACTERS_PER_TOKEN = 3
# Thinking and tool calls are billed but not heard. Whole replies in the real check averaged 110.
UNSEEN_OUTPUT_TOKENS = 150


@dataclass
class Usage:
    input: int = 0
    cache_write: int = 0
    cache_read: int = 0
    output: int = 0

    def add(self, other: "Usage") -> None:
        self.input += other.input
        self.cache_write += other.cache_write
        self.cache_read += other.cache_read
        self.output += other.output

    def cost(self, prices: Prices) -> float:
        return (
            self.input * prices.input
            + self.cache_write * prices.cache_write
            + self.cache_read * prices.cache_read
            + self.output * prices.output
        ) / 1_000_000


class Reply(NamedTuple):
    content: list[dict[str, Any]]
    stop_reason: str | None
    usage: Usage


class ModelUnavailable(Exception):
    """The model didn't answer. charged says whether the call may still have cost something."""

    def __init__(self, reason: str, *, charged: bool) -> None:
        super().__init__(reason)
        self.charged = charged


class Model(Protocol):
    """on_input hears what the prompt cost as soon as the reply starts, in case it never ends."""

    async def reply(
        self,
        *,
        system: str,
        tools: list[dict[str, Any]],
        messages: list[dict[str, Any]],
        may_use_tools: bool,
        on_input: Callable[[Usage], None],
        on_text: Callable[[str], None],
    ) -> Reply: ...


class Claude:
    def __init__(
        self,
        api_key: SecretStr,
        *,
        model: str,
        effort: str,
        max_tokens: int,
        timeout_seconds: float,
        http_client: anthropic.DefaultAsyncHttpxClient | None = None,
    ) -> None:
        self.client = anthropic.AsyncAnthropic(
            api_key=api_key.get_secret_value(), max_retries=1, http_client=http_client
        )
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds

    async def reply(
        self,
        *,
        system: str,
        tools: list[dict[str, Any]],
        messages: list[dict[str, Any]],
        may_use_tools: bool,
        on_input: Callable[[Usage], None],
        on_text: Callable[[str], None],
    ) -> Reply:
        request: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "output_config": {"effort": self.effort},
            # The tools and prompt are the same for everyone, so they get a cache entry of their
            # own. The second marker follows the end of this chat.
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "cache_control": {"type": "ephemeral"},
            "tools": tools,
            "tool_choice": {"type": "auto" if may_use_tools else "none"},
            "messages": messages,
        }
        try:
            async with (
                asyncio.timeout(self.timeout_seconds),
                self.client.messages.stream(**request) as stream,
            ):
                async for event in stream:
                    if event.type == "message_start":
                        on_input(read_usage(event.message.usage))
                    elif event.type == "text":
                        on_text(event.text)
                message = await stream.get_final_message()
        except anthropic.APIStatusError as error:
            # Refused before any work was done. An error in mid-stream has status 200 instead.
            reason = f"{type(error).__name__} {error.status_code} {error.request_id}"
            raise ModelUnavailable(reason, charged=error.status_code < 400) from error
        except (anthropic.APIError, ValueError, TimeoutError) as error:
            raise ModelUnavailable(type(error).__name__, charged=True) from error
        if message.stop_reason is None:
            # The connection closed early, and the SDK hands over the half it has.
            raise ModelUnavailable("cut off", charged=True)
        return Reply(
            content=[block.to_dict() for block in message.content],
            stop_reason=message.stop_reason,
            usage=read_usage(message.usage),
        )


def read_usage(used: anthropic.types.Usage) -> Usage:
    return Usage(
        input=used.input_tokens,
        cache_write=used.cache_creation_input_tokens or 0,
        cache_read=used.cache_read_input_tokens or 0,
        output=used.output_tokens,
    )


def estimate_usage(*, sent_before: str, new: str, heard: str, known: Usage | None) -> Usage:
    """Guess what an unfinished reply used, from what was sent and what was heard of it.

    The prompt's real cost is known once the reply has started. Until then, assume that what was
    sent before comes from the cache.
    """
    prompt = known or Usage(
        cache_write=len(new) // CHARACTERS_PER_TOKEN,
        cache_read=len(sent_before) // CHARACTERS_PER_TOKEN,
    )
    output = UNSEEN_OUTPUT_TOKENS + len(heard) // CHARACTERS_PER_TOKEN
    return Usage(prompt.input, prompt.cache_write, prompt.cache_read, output)
