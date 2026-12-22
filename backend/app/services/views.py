from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, WithJsonSchema

from app.domain.guardrails import MAX_QUANTITY
from app.domain.text import AllergyWords, OptionalText

# The schema shows the limits but any value is accepted, so our own check can word the refusal.
QuantityToAdd = Annotated[
    object, WithJsonSchema({"type": "integer", "minimum": 1, "maximum": MAX_QUANTITY})
]
QuantityToSet = Annotated[
    object,
    WithJsonSchema(
        {"type": "integer", "minimum": 0, "maximum": MAX_QUANTITY, "description": "0 removes it."}
    ),
]


class DishView(BaseModel):
    id: str
    name: str
    restaurant_id: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    eta_minutes: int
    rating: float
    safe_for_you: bool
    blocked_reasons: list[str]


class SearchFilters(BaseModel):
    """Each filter narrows the results. The profile's diet and allergens always apply as well."""

    query: OptionalText = None
    cuisine: OptionalText = None
    veg: bool = False
    max_price: int | None = Field(default=None, ge=1)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    max_eta_minutes: int | None = Field(default=None, ge=1)
    min_spice: int | None = Field(default=None, ge=0, le=5)
    max_spice: int | None = Field(default=None, ge=0, le=5)
    avoid: AllergyWords = []
    include_closed: bool = False
    limit: int = Field(default=10, ge=1, le=25)


class RestaurantMatch(BaseModel):
    id: str
    name: str
    cuisine: str
    rating: float
    is_open: bool
    open_hours: str
    description: str
    notice: str | None
    distance_km: float
    best_eta_minutes: int
    safe_dish_count: int
    top_matches: list[DishView]


class BlockedMatch(BaseModel):
    dish_name: str
    restaurant_name: str
    reason: str


class SearchResults(BaseModel):
    results: list[RestaurantMatch]
    exact_match: bool
    applied_filters: dict[str, Any]
    empty_reason: str | None = None
    blocked_matches: list[BlockedMatch] = []


class MenuRestaurant(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    is_open: bool
    open_hours: str
    description: str
    notice: str | None
    deliverable: bool


class Menu(BaseModel):
    restaurant: MenuRestaurant
    dishes: list[DishView]


class CartLine(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price: int
    line_total: int
    safe_for_you: bool
    blocked_reasons: list[str]


class CartView(BaseModel):
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    lines: list[CartLine] = []
    subtotal: int = 0
    total: int = 0
    eta_minutes: int | None = None
    deliverable: bool = True
    delivery_problem: str | None = None


class AddedToCart(BaseModel):
    cart: CartView
    added: CartLine


class OrderCheck(BaseModel):
    name: str
    passed: bool
    detail: str


class OrderPreview(BaseModel):
    confirmation_id: str
    expires_at: datetime
    cart: CartView
    delivery_address: str
    total: int
    requires_ack: list[str]
    checks: list[OrderCheck]
    unverified_allergens: list[str]


class PlacedOrder(BaseModel):
    order_id: str
    status: Literal["PLACED"] = "PLACED"
    total: int
    eta_minutes: int
    delivery_address: str
    placed_at: datetime


class OrderStep(BaseModel):
    status: str
    at: datetime


class OrderStatus(BaseModel):
    order_id: str
    status: str
    timeline: list[OrderStep]
    eta_minutes: int
    minutes_remaining: int | None
    cancellable: bool


class CancelledOrder(BaseModel):
    order_id: str
    status: Literal["CANCELLED"] = "CANCELLED"


class ProfileView(BaseModel):
    diet: str
    allergens: list[str]
    budget: int
    city: str
    address: str
