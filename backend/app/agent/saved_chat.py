"""A saved chat with everything the website needs to draw it again after a reload."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select

from app.agent import history
from app.agent.chats import find_chat, read_language, read_order, read_placed, read_steps
from app.agent.confirmation import PendingOrder
from app.agent.events import OrderEvent, PlacedTicket, PreviewEvent, Ticket
from app.agent.words import words_for
from app.db.models import Confirmation, Order, Restaurant
from app.domain.chat_limits import ChatLimits
from app.domain.language import Language
from app.services.cart import CartRow, describe_cart, load_items
from app.services.context import Context
from app.services.profile import describe_profile
from app.services.usual import UsualOrder, find_usual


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
    language: Language
    # Something to offer in a chat that hasn't started, while the cart is empty.
    usual: UsualOrder | None


async def read_chat(ctx: Context, chat_id: UUID) -> SavedChat:
    chat = await find_chat(ctx.session, ctx.user.id, chat_id)
    pending, language = read_order(chat.pending), read_language(chat.pending)
    confirmation = await find_confirmation(ctx, pending) if pending else None
    usable = pending and confirmation and can_still_order(ctx, pending, confirmation)
    messages: list[dict[str, Any]] = chat.messages
    cart = await describe_ticket(ctx)
    return SavedChat(
        id=chat.id,
        messages=history.readable(messages, read_steps(chat.pending)),
        limits=ChatLimits.model_validate(chat.session_constraints),
        cart=words_for(language).cart(cart),
        preview=pending.preview if pending and usable else None,
        placed=await find_late_order(ctx, pending, confirmation) or read_placed(chat.pending),
        busy=chat.busy_until is not None and chat.busy_until > ctx.now,
        language=language,
        usual=None if messages or cart.lines else await find_usual(ctx),
    )


async def find_confirmation(ctx: Context, pending: PendingOrder) -> Confirmation | None:
    return await ctx.session.scalar(
        select(Confirmation).where(
            Confirmation.id == pending.preview.confirmation_id,
            Confirmation.user_id == ctx.user.id,
        )
    )


def can_still_order(ctx: Context, pending: PendingOrder, confirmation: Confirmation) -> bool:
    """Say whether this ticket is alive, since the cart or profile may have changed elsewhere."""
    return (
        not pending.expired(ctx.now)
        and pending.profile == describe_profile(ctx.user).model_dump()
        and confirmation.used_at is None
        and confirmation.revoked_at is None
    )


async def find_late_order(
    ctx: Context, pending: PendingOrder | None, confirmation: Confirmation | None
) -> PlacedTicket | None:
    """Find an order whose answer never reached Genie, so nobody is told it wasn't placed."""
    if pending is None or confirmation is None or confirmation.order_id is None:
        return None
    order = await ctx.session.get_one(Order, confirmation.order_id)
    receipt = OrderEvent(
        order_id=order.id,
        total=order.total,
        eta_minutes=order.eta_minutes,
        delivery_address=pending.preview.delivery_address,
        placed_at=order.placed_at,
    )
    return PlacedTicket(order=receipt, ticket=pending.preview)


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
