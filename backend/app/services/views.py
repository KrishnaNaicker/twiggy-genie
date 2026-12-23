from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.services import inputs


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

    query: inputs.Query = None
    cuisine: inputs.Cuisine = None
    veg: inputs.VegOnly = False
    max_price: inputs.MaxPrice = None
    min_rating: inputs.MinRating = None
    max_eta_minutes: inputs.MaxEtaMinutes = None
    min_spice: inputs.MinSpice = None
    max_spice: inputs.MaxSpice = None
    avoid: inputs.Avoid = []
    include_closed: inputs.IncludeClosed = False
    limit: inputs.Limit = 10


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
    # Whether the city has what was asked for at all, when the results don't have exactly that.
    availability: str | None = None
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


class CartResult(BaseModel):
    cart: CartView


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


class PastOrderLine(BaseModel):
    name: str
    quantity: int
    line_total: int


class PastOrder(BaseModel):
    order_id: str
    restaurant_name: str
    lines: list[PastOrderLine]
    total: int
    delivery_address: str
    placed_at: datetime
    status: str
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
