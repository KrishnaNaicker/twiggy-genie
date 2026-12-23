from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.agent.events import OrderStatusEvent
from app.api.dependencies import AppSettings, CurrentContext, StreamCaller
from app.api.streams import follow_order, stream_response
from app.db.models import User
from app.services import orders
from app.services.context import Context
from app.services.views import CancelledOrder, OrderStatus, PastOrder

router = APIRouter(prefix="/api/orders")


@router.get("")
async def list_orders(ctx: CurrentContext) -> list[PastOrder]:
    return await orders.list_orders(ctx)


@router.get("/latest")
async def track_latest_order(ctx: CurrentContext) -> OrderStatus:
    return await orders.track_order(ctx)


@router.get("/{order_id}")
async def track_order(ctx: CurrentContext, order_id: str) -> OrderStatus:
    return await orders.track_order(ctx, order_id)


@router.post("/{order_id}/cancel")
async def cancel_order(ctx: CurrentContext, order_id: str) -> CancelledOrder:
    return await orders.cancel_order(ctx, order_id)


@router.get("/{order_id}/events")
async def stream_order(
    order_id: str, request: Request, caller: StreamCaller, settings: AppSettings
) -> StreamingResponse:
    state = request.app.state

    async def read_status() -> OrderStatusEvent:
        # A connection per look, since a delivery can be watched for minutes.
        async with state.sessions() as session:
            user = await session.get_one(User, caller.user_id)
            ctx = Context(session, user, settings, now=state.clock())
            status = await orders.track_order(ctx, order_id)
        return OrderStatusEvent(**status.model_dump())

    chunks = follow_order(
        await read_status(),
        read_status,
        poll_seconds=settings.order_poll_seconds,
        keep_alive_seconds=settings.stream_keep_alive_seconds,
    )
    return stream_response(chunks)
