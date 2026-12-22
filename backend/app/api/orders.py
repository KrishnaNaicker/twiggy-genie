from fastapi import APIRouter

from app.api.dependencies import CurrentContext
from app.services import orders
from app.services.views import CancelledOrder, OrderStatus

router = APIRouter(prefix="/api/orders")


@router.get("/latest")
async def track_latest_order(ctx: CurrentContext) -> OrderStatus:
    return await orders.track_order(ctx)


@router.get("/{order_id}")
async def track_order(ctx: CurrentContext, order_id: str) -> OrderStatus:
    return await orders.track_order(ctx, order_id)


@router.post("/{order_id}/cancel")
async def cancel_order(ctx: CurrentContext, order_id: str) -> CancelledOrder:
    return await orders.cancel_order(ctx, order_id)
