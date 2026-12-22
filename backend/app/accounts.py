from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ApiToken, User
from app.domain.allergens import normalise_allergens
from app.domain.cities import find_city
from app.security import hash_token, new_token


def build_user(
    *, name: str, diet: str, allergens: list[str], budget: int, city: str, address_line: str
) -> User:
    """Create a user located at their city's centre, since we don't geocode addresses."""
    known, custom = normalise_allergens(allergens)
    centre = find_city(city)
    return User(
        name=name,
        diet=diet,
        allergens=known,
        custom_allergens=custom,
        budget=budget,
        city=centre.name,
        address_line=address_line,
        lat=centre.lat,
        lng=centre.lng,
    )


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
