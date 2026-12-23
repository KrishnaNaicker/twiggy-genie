"""Send events to a browser as they happen (server-sent events)."""

import asyncio
from collections.abc import AsyncIterator

from fastapi.responses import StreamingResponse

from app.agent.events import Event
from app.agent.turn import Turn

# Browsers skip lines that start with a colon. Proxies only see that the stream is alive.
KEEP_ALIVE = ": keep-alive\n\n"


def stream_response(chunks: AsyncIterator[str]) -> StreamingResponse:
    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(chunks, media_type="text/event-stream", headers=headers)


def encode(event: Event) -> str:
    return f"event: {event.name}\ndata: {event.model_dump_json()}\n\n"


async def follow_turn(
    turn: Turn, reply: asyncio.Task[None], keep_alive_seconds: float
) -> AsyncIterator[str]:
    """Pass on a reply's events. If the user leaves, stop the model but never a placing order."""
    try:
        while True:
            try:
                event = await asyncio.wait_for(turn.events.get(), keep_alive_seconds)
            except TimeoutError:
                yield KEEP_ALIVE
                continue
            if event is None:
                return
            yield encode(event)
    finally:
        if turn.can_be_stopped:
            reply.cancel()
