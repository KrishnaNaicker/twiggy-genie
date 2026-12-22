from fastapi import APIRouter
from pydantic import BaseModel

from app.api.dependencies import CurrentContext
from app.services import cart
from app.services.inputs import QuantityToAdd, QuantityToSet
from app.services.views import AddedToCart, CartView

router = APIRouter(prefix="/api/cart")


class AddItemRequest(BaseModel):
    dish_id: str
    quantity: QuantityToAdd = 1
    restaurant_id: str | None = None
    replace_cart: bool = False


class SetQuantityRequest(BaseModel):
    quantity: QuantityToSet


@router.get("")
async def view_cart(ctx: CurrentContext) -> CartView:
    return await cart.view_cart(ctx)


@router.post("/items")
async def add_to_cart(ctx: CurrentContext, body: AddItemRequest) -> AddedToCart:
    return await cart.add_to_cart(
        ctx,
        body.dish_id,
        body.quantity,
        restaurant_id=body.restaurant_id,
        replace_cart=body.replace_cart,
    )


@router.put("/items/{dish_id}")
async def update_cart_item(ctx: CurrentContext, dish_id: str, body: SetQuantityRequest) -> CartView:
    return await cart.update_cart_item(ctx, dish_id, body.quantity)
