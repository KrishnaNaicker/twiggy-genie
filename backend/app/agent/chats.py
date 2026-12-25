"""Saved conversations. Every query names the user, so nobody can reach another person's chat."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agent.confirmation import PendingOrder
from app.agent.events import PlacedTicket, Step
from app.agent.limited_shop import Offer
from app.agent.redo import Attempt
from app.db.models import Conversation
from app.domain.chat_limits import ChatLimits
from app.domain.errors import RuleError
from app.domain.language import Language
from app.services.context import Clock


class LostTurn(Exception):
    """This reply took so long that the chat was handed to another one."""


@dataclass
class Chat:
    """One conversation while Genie is replying in it. Messages are kept exactly as sent."""

    id: UUID
    user_id: UUID
    turn_id: UUID
    messages: list[dict[str, Any]]
    prompt_version: str
    limits: ChatLimits
    order: PendingOrder | None = None
    offer: Offer | None = None
    placed: PlacedTicket | None = None
    steps: list[Step] = field(default_factory=list)
    attempt: Attempt | None = None
    # Hindi words that may be allergens, but that we can't read. Each stays open, and "Not
    # confirmed" on every ticket, until the user says what it is.
    unread: list[str] = field(default_factory=list)
    # The one that Genie's last words asked about, all it ever asked about, and what was no food.
    asking: str | None = None
    asked: list[str] = field(default_factory=list)
    not_food: list[str] = field(default_factory=list)
    # Those called an allergy, which only their name can close, and those that have been named.
    allergies: list[str] = field(default_factory=list)
    named: list[str] = field(default_factory=list)
    language: Language = "en"


class Chats:
    def __init__(
        self, sessions: async_sessionmaker[AsyncSession], clock: Clock, busy_seconds: int
    ) -> None:
        self.sessions = sessions
        self.clock = clock
        self.busy_for = timedelta(seconds=busy_seconds)

    async def create(self, user_id: UUID) -> UUID:
        async with self.sessions() as session:
            conversation = Conversation(user_id=user_id)
            session.add(conversation)
            await session.commit()
            return conversation.id

    async def claim(self, user_id: UUID, chat_id: UUID) -> Chat:
        """Reserve the chat for one reply. A reservation nobody renews runs out by itself."""
        now, turn_id = self.clock(), uuid4()
        async with self.sessions() as session:
            claimed = await session.scalar(
                update(Conversation)
                .where(
                    Conversation.id == chat_id,
                    Conversation.user_id == user_id,
                    or_(Conversation.busy_until.is_(None), Conversation.busy_until <= now),
                )
                .values(turn_id=turn_id, busy_until=now + self.busy_for)
                .returning(Conversation)
            )
            await session.commit()
            if claimed is None:
                await find_chat(session, user_id, chat_id)
        if claimed is None:
            raise RuleError("CHAT_BUSY", "Genie is still replying in this chat. Give it a moment.")
        return open_chat(claimed, turn_id)

    async def save(self, chat: Chat) -> None:
        """Save progress and renew the reservation."""
        await self.write(chat, busy_until=self.clock() + self.busy_for)

    async def finish(self, chat: Chat) -> None:
        await self.write(chat, busy_until=None, turn_id=None)

    async def write(self, chat: Chat, **reservation: Any) -> None:
        async with self.sessions() as session:
            saved = await session.scalar(
                update(Conversation)
                .where(
                    Conversation.id == chat.id,
                    Conversation.user_id == chat.user_id,
                    Conversation.turn_id == chat.turn_id,
                )
                .values(
                    messages=chat.messages,
                    prompt_version=chat.prompt_version,
                    session_constraints=chat.limits.model_dump(mode="json"),
                    pending=describe_pending(chat),
                    **reservation,
                )
                .returning(Conversation.id)
            )
            await session.commit()
        if saved is None:
            raise LostTurn


async def find_chat(session: AsyncSession, user_id: UUID, chat_id: UUID) -> Conversation:
    conversation = await session.scalar(
        select(Conversation).where(Conversation.id == chat_id, Conversation.user_id == user_id)
    )
    if conversation is None:
        raise RuleError("CONVERSATION_NOT_FOUND", "You have no chat with that id.")
    return conversation


def open_chat(saved: Conversation, turn_id: UUID) -> Chat:
    pending = saved.pending
    return Chat(
        id=saved.id,
        user_id=saved.user_id,
        turn_id=turn_id,
        messages=list(saved.messages),
        prompt_version=saved.prompt_version,
        limits=ChatLimits.model_validate(saved.session_constraints),
        order=read_order(pending),
        offer=Offer(*pending["offer"]) if pending.get("offer") else None,
        placed=read_placed(pending),
        steps=read_steps(pending),
        attempt=Attempt.model_validate(pending["attempt"]) if pending.get("attempt") else None,
        unread=list(pending.get("unread", [])),
        asking=pending.get("asking"),
        asked=list(pending.get("asked", [])),
        not_food=list(pending.get("not_food", [])),
        allergies=list(pending.get("allergies", [])),
        named=list(pending.get("named", [])),
        language=read_language(pending),
    )


def read_order(pending: Mapping[str, Any]) -> PendingOrder | None:
    return PendingOrder.model_validate(pending["order"]) if pending.get("order") else None


def read_placed(pending: Mapping[str, Any]) -> PlacedTicket | None:
    return PlacedTicket.model_validate(pending["placed"]) if pending.get("placed") else None


def read_language(pending: Mapping[str, Any]) -> Language:
    return "hinglish" if pending.get("language") == "hinglish" else "en"


def read_steps(pending: Mapping[str, Any]) -> list[Step]:
    return [Step.model_validate(step) for step in pending.get("steps", [])]


def describe_pending(chat: Chat) -> dict[str, Any]:
    return {
        "order": chat.order.model_dump(mode="json") if chat.order else None,
        "offer": list(chat.offer) if chat.offer else None,
        "placed": chat.placed.model_dump(mode="json") if chat.placed else None,
        "attempt": chat.attempt.model_dump(mode="json") if chat.attempt else None,
        "steps": [step.model_dump(mode="json") for step in chat.steps],
        "unread": chat.unread,
        "asking": chat.asking,
        "asked": chat.asked,
        "not_food": chat.not_food,
        "allergies": chat.allergies,
        "named": chat.named,
        "language": chat.language,
    }
