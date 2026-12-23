from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import find_user_by_token
from app.agent.genie import Genie
from app.agent.turn import Caller
from app.api.errors import ApiError
from app.api.rate_limit import RateLimits, client_key
from app.db.models import User
from app.services.context import Context
from app.settings import Settings


async def open_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessions() as session:
        yield session


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_rate_limits(request: Request) -> RateLimits:
    limits: RateLimits = request.app.state.rate_limits
    return limits


def get_client_key(request: Request) -> str:
    return client_key(request, get_settings(request).client_ip_header)


Session = Annotated[AsyncSession, Depends(open_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]
Limits = Annotated[RateLimits, Depends(get_rate_limits)]
ClientKey = Annotated[str, Depends(get_client_key)]
BearerToken = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


def not_signed_in() -> ApiError:
    return ApiError(
        401,
        "UNAUTHORIZED",
        "Send a valid token as 'Authorization: Bearer <token>'.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(bearer: BearerToken, session: Session) -> User:
    user = await find_user_by_token(session, bearer.credentials) if bearer else None
    if user is None:
        raise not_signed_in()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_context(
    request: Request, session: Session, user: CurrentUser, settings: AppSettings
) -> Context:
    return Context(session=session, user=user, settings=settings, now=request.app.state.clock())


CurrentContext = Annotated[Context, Depends(get_context)]


async def get_caller(request: Request, bearer: BearerToken, ip: ClientKey) -> Caller:
    """Identify the user of a stream. CurrentUser would hold its connection until the end."""
    if bearer is None:
        raise not_signed_in()
    async with request.app.state.sessions() as session:
        user = await find_user_by_token(session, bearer.credentials)
    if user is None:
        raise not_signed_in()
    return Caller(user.id, bearer.credentials, ip)


def get_genie(request: Request) -> Genie:
    genie: Genie | None = request.app.state.genie
    if genie is None:
        raise ApiError(503, "GENIE_UNAVAILABLE", "Genie isn't available right now.")
    return genie


StreamCaller = Annotated[Caller, Depends(get_caller)]
AppGenie = Annotated[Genie, Depends(get_genie)]
