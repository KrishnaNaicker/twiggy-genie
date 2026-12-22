from typing import Any

from pydantic import BaseModel, Field

from app.domain.text import OptionalText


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
