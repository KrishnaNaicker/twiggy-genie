from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ApiToken, User
from app.domain.allergens import normalise_allergens
from app.domain.cities import find_city
from app.domain.errors import RuleError
from app.security import hash_token, new_token


def build_user(
    *, name: str, diet: str, allergens: list[str], budget: int, city: str, address_line: str
) -> User:
    user = User(name=name, diet=diet, budget=budget, address_line=address_line)
    set_allergens(user, allergens)
    set_city(user, city)
    return user


def change_profile(user: User, changes: Mapping[str, Any]) -> None:
    """Apply the fields that were sent. The cart is left alone, and view_cart flags any problem."""
    city = changes.get("city", user.city)
    if city != user.city and "address" not in changes:
        raise RuleError(
            "ADDRESS_REQUIRED", f"Send a new address too when moving deliveries to {city}."
        )
    set_city(user, city)
    if "allergens" in changes:
        set_allergens(user, changes["allergens"])
    user.name = changes.get("name", user.name)
    user.diet = changes.get("diet", user.diet)
    user.budget = changes.get("budget", user.budget)
    user.address_line = changes.get("address", user.address_line)


def set_allergens(user: User, entries: list[str]) -> None:
    user.allergens, user.custom_allergens = normalise_allergens(entries)


def set_city(user: User, name: str) -> None:
    """Place the user at the city's centre, since we don't geocode addresses."""
    user.city, user.lat, user.lng = find_city(name)


async def issue_token(session: AsyncSession, user: User, *, label: str, days: int) -> str:
    """Return a new bearer token. Only its hash is stored, so it can't be shown again."""
    await session.flush()
    token = new_token()
    session.add(
        ApiToken(
            user_id=user.id,
            token_hash=hash_token(token),
            label=label,
            expires_at=datetime.now(UTC) + timedelta(days=days),
        )
    )
    return token


async def revoke_token(session: AsyncSession, token: str) -> None:
    await session.execute(
        update(ApiToken)
        .where(ApiToken.token_hash == hash_token(token), ApiToken.revoked_at.is_(None))
        .values(revoked_at=func.now())
    )


async def find_user_by_token(session: AsyncSession, token: str) -> User | None:
    return await session.scalar(
        select(User)
        .join(ApiToken, ApiToken.user_id == User.id)
        .where(
            ApiToken.token_hash == hash_token(token),
            ApiToken.revoked_at.is_(None),
            ApiToken.expires_at > func.now(),
        )
    )
