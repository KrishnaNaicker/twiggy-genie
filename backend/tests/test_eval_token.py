from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import Row, select
from sqlalchemy.orm import Session

from app.db.models import ApiToken, User
from app.security import hash_token

PROFILE = {"diet": "jain", "allergens": ["peanuts", "fish"], "city": "Mumbai", "budget": 400}


async def create_token(client: AsyncClient, **overrides: Any) -> str:
    response = await client.post("/api/eval/token", json=PROFILE | overrides)
    assert response.status_code == 200
    assert list(response.json()) == ["token"]
    token: str = response.json()["token"]
    return token


def stored_account(db: Session, token: str) -> Row[User, ApiToken]:
    return db.execute(
        select(User, ApiToken)
        .join(ApiToken, ApiToken.user_id == User.id)
        .where(ApiToken.token_hash == hash_token(token))
    ).one()


async def test_token_belongs_to_a_user_with_the_requested_profile(
    client: AsyncClient, db: Session
) -> None:
    user, _ = stored_account(db, await create_token(client))

    assert user.is_eval
    assert (user.diet, user.allergens, user.custom_allergens) == ("jain", ["peanut"], ["fish"])
    assert (user.city, user.budget) == ("Mumbai", 400)
    assert user.address_line == "Mumbai centre (test address)"
    assert (user.lat, user.lng) == (19.0590, 72.8782)


async def test_token_works_as_a_bearer_token(client: AsyncClient) -> None:
    token = await create_token(client)

    response = await client.get("/api/me", headers={"Authorization": f"Bearer {token}"})

    assert response.json()["diet"] == "jain"


async def test_every_call_creates_a_new_user(client: AsyncClient, db: Session) -> None:
    first, _ = stored_account(db, await create_token(client))
    second, _ = stored_account(db, await create_token(client))

    assert first.id != second.id


async def test_eval_tokens_last_forty_five_days(client: AsyncClient, db: Session) -> None:
    _, token = stored_account(db, await create_token(client))

    assert (token.expires_at - token.created_at).total_seconds() == pytest.approx(45 * 86400, abs=5)


async def test_allergens_and_budget_are_optional(client: AsyncClient, db: Session) -> None:
    response = await client.post("/api/eval/token", json={"diet": "veg", "city": "Bangalore"})

    user, _ = stored_account(db, response.json()["token"])
    assert (user.allergens, user.budget, user.city) == ([], 500, "Bengaluru")


@pytest.mark.parametrize(
    ("field", "value", "hint"),
    [
        ("diet", "vegan", "'veg', 'jain', 'eggetarian' or 'nonveg'"),
        ("city", "Gurgaon", "Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, Pune"),
        ("budget", -100, "greater than 0"),
    ],
)
async def test_bad_profiles_get_a_readable_error(
    client: AsyncClient, field: str, value: Any, hint: str
) -> None:
    response = await client.post("/api/eval/token", json=PROFILE | {field: value})

    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_REQUEST"
    assert response.json()["message"].startswith(f"{field}: ")
    assert hint in response.json()["message"]
