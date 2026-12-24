"""Everything Genie streams to the website. docs/GENIE_API.md explains when each one is sent."""

from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import BaseModel

from app.domain.chat_limits import ChatLimits
from app.domain.language import Language
from app.services.views import CartLine, CartView, OrderStatus, PlacedOrder

type NeedId = Literal["HIGH_VALUE", "OVER_BUDGET", "UNVERIFIED_ALLERGENS"]


class Event(BaseModel):
    name: ClassVar[str]


class TextEvent(Event):
    name = "text"
    text: str


class LanguageEvent(Event):
    """The chat's language changed. It comes before anything else in the reply."""

    name = "language"
    language: Language


class ToolCallEvent(Event):
    name = "tool_call"
    id: str
    tool: str
    label: str
    arguments: dict[str, Any]


class ToolResultEvent(Event):
    name = "tool_result"
    id: str
    ok: bool
    summary: str
    code: str | None = None


class TicketLine(CartLine):
    veg_type: str
    spice_level: int
    allergens: list[str]


class Ticket(CartView):
    lines: list[TicketLine]  # type: ignore[assignment]
    restaurant_rating: float | None = None


class CartEvent(Event):
    name = "cart"
    cart: Ticket
    limits: ChatLimits


class Stamp(BaseModel):
    id: str
    label: str
    confirmed: bool
    detail: str


class Need(BaseModel):
    """Something the user has to accept separately before the order can be placed."""

    id: NeedId
    text: str


class MentionedAllergens(BaseModel):
    """Allergens in a dish that the user named in this chat without ruling them out."""

    dish_id: str
    name: str
    allergens: list[str]


class PreviewEvent(Event):
    name = "preview"
    confirmation_id: str
    expires_at: datetime
    cart: Ticket
    delivery_address: str
    total: int
    stamps: list[Stamp]
    needs: list[Need]
    mentioned_allergens: list[MentionedAllergens] = []


class OrderEvent(PlacedOrder, Event):
    name = "order"


class OrderStatusEvent(OrderStatus, Event):
    name = "order_status"


class Step(BaseModel):
    """A finished tool call, kept so that a saved chat can show it again."""

    id: str
    tool: str
    label: str
    ok: bool
    summary: str
    code: str | None = None
    # How many messages the chat had at the time, which tells the reply it belongs to.
    at: int


class PlacedTicket(BaseModel):
    """The latest order from a chat, with the ticket the user said yes to."""

    order: OrderEvent
    ticket: PreviewEvent


class DoneEvent(Event):
    name = "done"
    reason: Literal["answered", "question", "awaiting_yes", "ordered", "delivery_finished"]


class ErrorEvent(Event):
    name = "error"
    code: str
    message: str
    retryable: bool
