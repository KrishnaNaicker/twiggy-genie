"""What all chats share: the model, the prompt, the tools and the daily limits."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent import history
from app.agent.chats import Chats
from app.agent.events import DoneEvent
from app.agent.model import PRICES, Claude, Model
from app.agent.prompt import PROMPT, prompt_version
from app.agent.shop import Shop
from app.agent.spending import Spending
from app.agent.tools import describe_tools
from app.agent.turn import Caller, Turn
from app.domain.errors import RuleError
from app.services.context import Clock
from app.settings import Settings

# Room for the longest chat's input, on top of the longest possible answer.
INPUT_ALLOWANCE_TOKENS = 5_000
SHUTDOWN_SECONDS = 10


class Genie:
    def __init__(
        self,
        settings: Settings,
        sessions: async_sessionmaker[AsyncSession],
        clock: Clock,
        model: Model,
    ) -> None:
        self.settings = settings
        self.clock = clock
        self.model = model
        self.prices = PRICES[settings.genie_model]
        self.chats = Chats(sessions, clock, settings.genie_busy_seconds)
        self.spending = Spending(sessions, clock)
        self.prompt = PROMPT
        self.prompt_version = ""
        self.tools: list[dict[str, Any]] = []
        self.running: set[asyncio.Task[None]] = set()
        # Failed calls in a row, over all chats. One answer ends the outage.
        self.outage_calls = 0

    @property
    def most_a_call_costs(self) -> float:
        output = self.settings.genie_max_tokens * self.prices.output
        return (output + INPUT_ALLOWANCE_TOKENS * self.prices.cache_write) / 1_000_000

    async def load_tools(self, shop: Shop) -> None:
        """Read the tool list once. A change to it within a chat would undo the prompt cache."""
        if not self.tools:
            self.tools = describe_tools(await shop.list_tools())
            self.prompt_version = prompt_version(self.settings.genie_model, self.tools)

    async def start(
        self, caller: Caller, chat_id: UUID, act: Callable[[Turn], Awaitable[DoneEvent]]
    ) -> tuple[Turn, asyncio.Task[None]]:
        """Take the chat and reply in the background, so the caller only has to pass on events."""
        chat = await self.chats.claim(caller.user_id, chat_id)
        if len(history.user_texts(chat.messages)) >= self.settings.genie_messages_per_chat:
            await self.chats.finish(chat)
            raise RuleError(
                "CHAT_FULL", "This chat has got long. Start a new one, and your cart comes along."
            )
        turn = Turn(self, caller, chat)
        reply = asyncio.create_task(turn.run(act))
        self.running.add(reply)
        reply.add_done_callback(self.running.discard)
        return turn, reply

    async def close(self) -> None:
        """Let replies that are being written down finish before the server stops."""
        if self.running:
            await asyncio.wait(self.running, timeout=SHUTDOWN_SECONDS)


def build_genie(
    settings: Settings,
    sessions: async_sessionmaker[AsyncSession],
    clock: Clock,
    model: Model | None = None,
) -> Genie | None:
    """Return None when there is no API key. The rest of Twiggy works without Genie."""
    if model is None:
        if settings.anthropic_api_key is None:
            return None
        model = Claude(
            settings.anthropic_api_key,
            model=settings.genie_model,
            effort=settings.genie_effort,
            max_tokens=settings.genie_max_tokens,
            timeout_seconds=settings.genie_model_timeout_seconds,
        )
    return Genie(settings, sessions, clock, model)
