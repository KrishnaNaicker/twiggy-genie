from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.accounts import build_user, issue_token, revoke_token
from app.api.dependencies import (
    AppSettings,
    BearerToken,
    ClientKey,
    CurrentContext,
    CurrentUser,
    Limits,
    Session,
    not_signed_in,
)
from app.api.errors import ApiError
from app.api.schemas import (
    LoginRequest,
    ProfileChanges,
    ProfileResponse,
    SignupRequest,
    TokenResponse,
)
from app.db.models import User
from app.security import hash_password, password_matches
from app.services import profile

router = APIRouter(prefix="/api")


def limit_signups(limits: Limits, client: ClientKey) -> None:
    limits.signups.check(client)


def limit_logins(limits: Limits, client: ClientKey) -> None:
    limits.logins.check(client)


@router.post("/auth/signup", status_code=201, dependencies=[Depends(limit_signups)])
async def signup(body: SignupRequest, session: Session, settings: AppSettings) -> TokenResponse:
    user = build_user(
        name=body.name,
        diet=body.diet,
        allergens=body.allergens,
        budget=body.budget,
        city=body.city,
        address_line=body.address,
    )
    user.email = body.email
    user.password_hash = await hash_password(body.password)
    session.add(user)
    try:
        token = await issue_token(session, user, label="web", days=settings.login_token_days)
    except IntegrityError as error:
        raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.") from error
    await session.commit()
    return TokenResponse(token=token)


@router.post("/auth/login", dependencies=[Depends(limit_logins)])
async def login(
    body: LoginRequest, session: Session, settings: AppSettings, limits: Limits
) -> TokenResponse:
    limits.logins_per_email.check(body.email.lower())
    user = await session.scalar(select(User).where(User.email == body.email))
    stored_hash = user.password_hash if user else None
    # Hand the connection back first, or logins queueing to hash would drain the pool.
    await session.commit()
    matches = await password_matches(body.password, stored_hash)
    if user is None or not matches:
        raise ApiError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
    token = await issue_token(session, user, label="web", days=settings.login_token_days)
    await session.commit()
    return TokenResponse(token=token)


@router.post("/auth/logout", status_code=204)
async def logout(bearer: BearerToken, session: Session) -> None:
    """End this login for good. A token that has already ended needs nothing more."""
    if bearer is None:
        raise not_signed_in()
    await revoke_token(session, bearer.credentials)
    await session.commit()


@router.get("/me")
async def read_profile(user: CurrentUser) -> ProfileResponse:
    return describe_account(user)


@router.patch("/me")
async def update_profile(body: ProfileChanges, ctx: CurrentContext) -> ProfileResponse:
    await profile.update_profile(ctx, body.model_dump(exclude_unset=True))
    return describe_account(ctx.user)


def describe_account(user: User) -> ProfileResponse:
    food_and_address = profile.describe_profile(user).model_dump()
    return ProfileResponse(name=user.name, email=user.email, **food_and_address)
