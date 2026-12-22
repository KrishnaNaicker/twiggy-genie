from pydantic import BaseModel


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
