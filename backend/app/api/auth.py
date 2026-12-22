from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.accounts import build_user, issue_token
from app.api.dependencies import AppSettings, CurrentUser, Session
from app.api.errors import ApiError
from app.api.schemas import LoginRequest, ProfileResponse, SignupRequest, TokenResponse
from app.db.models import User
from app.security import hash_password, password_matches

router = APIRouter(prefix="/api")


@router.post("/auth/signup", status_code=201)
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
    user.password_hash = await run_in_threadpool(hash_password, body.password)
    session.add(user)
    try:
        token = await issue_token(session, user, label="web", days=settings.login_token_days)
    except IntegrityError as error:
        raise ApiError(409, "EMAIL_TAKEN", "An account with this email already exists.") from error
    await session.commit()
    return TokenResponse(token=token)


@router.post("/auth/login")
async def login(body: LoginRequest, session: Session, settings: AppSettings) -> TokenResponse:
    user = await session.scalar(select(User).where(User.email == body.email))
    stored_hash = user.password_hash if user else None
    matches = await run_in_threadpool(password_matches, body.password, stored_hash)
    if user is None or not matches:
        raise ApiError(401, "INVALID_CREDENTIALS", "Email or password is incorrect.")
    token = await issue_token(session, user, label="web", days=settings.login_token_days)
    await session.commit()
    return TokenResponse(token=token)


@router.get("/me")
async def read_profile(user: CurrentUser) -> ProfileResponse:
    return ProfileResponse(
        name=user.name,
        email=user.email,
        diet=user.diet,
        allergens=user.allergens + user.custom_allergens,
        budget=user.budget,
        city=user.city,
        address=user.address_line,
    )
