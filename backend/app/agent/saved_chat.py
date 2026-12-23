"""A saved chat with everything the website needs to draw it again after a reload."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select

from app.agent import history
from app.agent.chats import find_chat, read_order, read_placed, read_steps
from app.agent.confirmation import PendingOrder
from app.agent.events import PlacedTicket, PreviewEvent, Ticket
from app.db.models import Confirmation, Restaurant
from app.domain.chat_limits import ChatLimits
from app.services.cart import CartRow, describe_cart, load_items
from app.services.context import Context
from app.services.profile import describe_profile


class SavedChat(BaseModel):
    id: UUID
    messages: list[history.ReadableMessage]
    limits: ChatLimits
    cart: Ticket
    # Null unless it can still be ordered as it stands.
    preview: PreviewEvent | None
    # This chat's latest order. Its status comes from the order's own stream.
    placed: PlacedTicket | None
    # Genie is still replying, so ask again in a moment.
    busy: bool


async def read_chat(ctx: Context, chat_id: UUID) -> SavedChat:
    chat = await find_chat(ctx.session, ctx.user.id, chat_id)
    pending = read_order(chat.pending)
    usable = pending is not None and await can_still_order(ctx, pending)
    messages: list[dict[str, Any]] = chat.messages
    return SavedChat(
        id=chat.id,
        messages=history.readable(messages, read_steps(chat.pending)),
        limits=ChatLimits.model_validate(chat.session_constraints),
        cart=await describe_ticket(ctx),
        preview=pending.preview if pending and usable else None,
        placed=read_placed(chat.pending),
        busy=chat.busy_until is not None and chat.busy_until > ctx.now,
    )


async def can_still_order(ctx: Context, pending: PendingOrder) -> bool:
    """Say whether this ticket is alive, since the cart or profile may have changed elsewhere."""
    if pending.expired(ctx.now) or pending.profile != describe_profile(ctx.user).model_dump():
        return False
    unused = select(Confirmation.id).where(
        Confirmation.id == pending.preview.confirmation_id,
        Confirmation.user_id == ctx.user.id,
        Confirmation.used_at.is_(None),
        Confirmation.revoked_at.is_(None),
    )
    return await ctx.session.scalar(unused) is not None


async def describe_ticket(ctx: Context) -> Ticket:
    items = await load_items(ctx)
    if not items:
        return Ticket(lines=[])
    restaurant = await ctx.session.get_one(Restaurant, items[0][1].restaurant_id)
    cart = describe_cart(ctx, restaurant, items).model_dump()
    lines = [line | dish_facts(row) for line, row in zip(cart["lines"], items, strict=True)]
    return Ticket.model_validate(cart | {"lines": lines, "restaurant_rating": restaurant.rating})


def dish_facts(row: CartRow) -> dict[str, Any]:
    _, dish = row
    return {
        "veg_type": dish.veg_type,
        "spice_level": dish.spice_level,
        "allergens": dish.allergens,
    }
