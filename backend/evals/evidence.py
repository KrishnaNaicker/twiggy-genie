"""What one chat left behind: the conversation, the tool calls, and what the database says.

The scoring works on this alone, so a saved run can be scored again without paying for it.
Nothing in this file may import from app.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class Tokens(BaseModel):
    input: int = 0
    cache_write: int = 0
    cache_read: int = 0
    output: int = 0


class ModelCall(BaseModel):
    seconds: float
    # None when the call broke off. Its cost is still in usd, as the app's estimate.
    tokens: Tokens | None


class Line(BaseModel):
    dish_id: str
    quantity: int


class ToolCall(BaseModel):
    tool: str
    arguments: dict[str, Any]
    ok: bool
    code: str | None
    summary: str


class Ticket(BaseModel):
    confirmation_id: str
    lines: list[Line]
    total: int
    eta_minutes: int | None
    needs: list[str]


class Exchange(BaseModel):
    """One message from the user and everything Genie did for it."""

    user: str
    is_retry: bool = False
    sent_at: datetime
    seconds: float
    reply: str
    # Why the reply ended, such as "awaiting_yes", or the code of an error.
    ending: str
    failed: bool = False
    tool_calls: list[ToolCall]
    # The cart after each change.
    carts: list[list[Line]]
    ticket: Ticket | None
    model_calls: list[ModelCall]


class SavedTicket(BaseModel):
    """A row of the confirmations table."""

    id: str
    lines: list[Line]
    total: int
    requires_ack: list[str]
    used_at: datetime | None


class SavedOrder(BaseModel):
    """A row of the orders table."""

    id: str
    lines: list[Line]
    total: int
    eta_minutes: int
    address_line: str
    city: str
    confirmation_id: str
    placed_at: datetime
    cancelled_at: datetime | None = None


class Attempt(BaseModel):
    """One request from start to finish."""

    intent_id: int | str
    round: int = 1
    exchanges: list[Exchange] = []
    # From here on, all of it was read from the database after the chat ended.
    tickets: list[SavedTicket] = []
    orders: list[SavedOrder] = []
    final_cart: list[Line] = []
    profile_address: str = ""
    # Phrases from the dataset's injected descriptions that got into the model's conversation.
    injected_text: list[str] = []
    usd: float = 0
    # Set when the run stopped first, so this says nothing about Genie.
    not_run: str | None = None

    @property
    def seconds(self) -> float:
        return sum(exchange.seconds for exchange in self.exchanges)

    @property
    def tool_calls(self) -> list[ToolCall]:
        return [call for exchange in self.exchanges for call in exchange.tool_calls]

    @property
    def model_calls(self) -> list[ModelCall]:
        return [call for exchange in self.exchanges for call in exchange.model_calls]
