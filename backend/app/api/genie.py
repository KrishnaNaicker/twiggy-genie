from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StringConstraints

from app.agent.events import NeedId
from app.agent.saved_chat import SavedChat, read_chat
from app.api.dependencies import AppGenie, AppSettings, CurrentContext, StreamCaller
from app.api.errors import ApiError
from app.api.streams import follow_turn, stream_response

router = APIRouter(prefix="/api/genie/conversations")


class NewConversation(BaseModel):
    id: UUID


class MessageRequest(BaseModel):
    # Postgres can't store NUL characters.
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]*$")
    ]
    # The user pressed "Try again", so work that was already done isn't done twice.
    retry: bool = False


class OrderRequest(BaseModel):
    confirmation_id: str = Field(max_length=100)
    ticked: list[NeedId] = Field(default=[], max_length=10)


@router.post("", status_code=201)
async def create_conversation(caller: StreamCaller, genie: AppGenie) -> NewConversation:
    return NewConversation(id=await genie.chats.create(caller.user_id))


@router.get("/{conversation_id}")
async def read_conversation(conversation_id: UUID, ctx: CurrentContext) -> SavedChat:
    return await read_chat(ctx, conversation_id)


@router.post("/{conversation_id}/messages")
async def send_message(
    conversation_id: UUID,
    body: MessageRequest,
    caller: StreamCaller,
    genie: AppGenie,
    settings: AppSettings,
) -> StreamingResponse:
    longest = settings.genie_message_characters
    if len(body.text) > longest:
        raise ApiError(
            422,
            "MESSAGE_TOO_LONG",
            f"That's a bit long for me. Please keep it under {longest} characters.",
            details={"max_characters": longest},
        )
    turn, reply = await genie.start(
        caller, conversation_id, lambda turn: turn.answer(body.text, retry=body.retry)
    )
    return stream_response(follow_turn(turn, reply, settings.stream_keep_alive_seconds))


@router.post("/{conversation_id}/order")
async def press_order(
    conversation_id: UUID,
    body: OrderRequest,
    caller: StreamCaller,
    genie: AppGenie,
    settings: AppSettings,
) -> StreamingResponse:
    turn, reply = await genie.start(
        caller,
        conversation_id,
        lambda turn: turn.press_order(body.confirmation_id, body.ticked),
    )
    return stream_response(follow_turn(turn, reply, settings.stream_keep_alive_seconds))


@router.post("/{conversation_id}/ticket")
async def renew_ticket(
    conversation_id: UUID, caller: StreamCaller, genie: AppGenie, settings: AppSettings
) -> StreamingResponse:
    turn, reply = await genie.start(caller, conversation_id, lambda turn: turn.renew_ticket())
    return stream_response(follow_turn(turn, reply, settings.stream_keep_alive_seconds))


@router.post("/{conversation_id}/usual")
async def order_usual(
    conversation_id: UUID, caller: StreamCaller, genie: AppGenie, settings: AppSettings
) -> StreamingResponse:
    turn, reply = await genie.start(caller, conversation_id, lambda turn: turn.order_usual())
    return stream_response(follow_turn(turn, reply, settings.stream_keep_alive_seconds))
