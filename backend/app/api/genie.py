from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StringConstraints

from app.agent import history
from app.agent.chats import read_order
from app.agent.events import NeedId, PreviewEvent
from app.api.dependencies import AppGenie, AppSettings, StreamCaller
from app.api.errors import ApiError
from app.api.streams import follow_turn, stream_response
from app.domain.chat_limits import ChatLimits

router = APIRouter(prefix="/api/genie/conversations")


class NewConversation(BaseModel):
    id: UUID


class SavedMessage(BaseModel):
    role: str
    text: str


class SavedConversation(BaseModel):
    id: UUID
    messages: list[SavedMessage]
    limits: ChatLimits
    preview: PreviewEvent | None


class MessageRequest(BaseModel):
    # Postgres can't store NUL characters.
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]*$")
    ]


class OrderRequest(BaseModel):
    confirmation_id: str = Field(max_length=100)
    ticked: list[NeedId] = Field(default=[], max_length=10)


@router.post("", status_code=201)
async def create_conversation(caller: StreamCaller, genie: AppGenie) -> NewConversation:
    return NewConversation(id=await genie.chats.create(caller.user_id))


@router.get("/{conversation_id}")
async def read_conversation(
    conversation_id: UUID, caller: StreamCaller, genie: AppGenie
) -> SavedConversation:
    saved = await genie.chats.read(caller.user_id, conversation_id)
    order = read_order(saved.pending)
    messages: list[dict[str, Any]] = saved.messages
    return SavedConversation(
        id=saved.id,
        messages=[SavedMessage(**message) for message in history.readable(messages)],
        limits=ChatLimits.model_validate(saved.session_constraints),
        preview=order.preview if order else None,
    )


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
    turn, reply = await genie.start(caller, conversation_id, lambda turn: turn.answer(body.text))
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
