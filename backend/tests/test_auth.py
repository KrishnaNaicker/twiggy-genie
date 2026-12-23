from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import Engine, func, select, update
from sqlalchemy.orm import Session

from app.db.models import ApiToken, User
from app.security import hash_token

PASSWORD = "correct horse battery"


def signup_body(**overrides: Any) -> dict[str, Any]:
    body = {
        "email": f"{uuid4().hex}@example.com",
        "password": PASSWORD,
        "name": "Asha",
        "diet": "jain",
        "allergens": ["Peanuts", "fish"],
        "city": "Bangalore",
        "budget": 700,
        "address": "12 MG Road",
    }
    return body | overrides


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def signed_up_token(client: AsyncClient, **overrides: Any) -> str:
    response = await client.post("/api/auth/signup", json=signup_body(**overrides))
    assert response.status_code == 201
    token: str = response.json()["token"]
    return token


async def test_signup_stores_a_normalised_profile(client: AsyncClient) -> None:
    body = signup_body()
    token = await signed_up_token(client, **body)

    response = await client.get("/api/me", headers=bearer(token))

    assert response.json() == {
        "name": "Asha",
        "email": body["email"],
        "diet": "jain",
        "allergens": ["peanut", "fish"],
        "budget": 700,
        "city": "Bengaluru",
        "address": "12 MG Road",
    }


async def test_login_returns_a_working_token(client: AsyncClient) -> None:
    body = signup_body()
    await signed_up_token(client, **body)

    login = await client.post(
        "/api/auth/login", json={"email": body["email"].upper(), "password": PASSWORD}
    )

    profile = await client.get("/api/me", headers=bearer(login.json()["token"]))
    assert profile.json()["email"] == body["email"]


async def test_wrong_password_and_unknown_email_look_the_same(client: AsyncClient) -> None:
    body = signup_body()
    await signed_up_token(client, **body)

    wrong_password = await client.post(
        "/api/auth/login", json={"email": body["email"], "password": "not the password"}
    )
    unknown_email = await client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


async def test_an_email_can_only_sign_up_once(client: AsyncClient) -> None:
    body = signup_body()
    await signed_up_token(client, **body)

    again = await client.post("/api/auth/signup", json=body | {"email": body["email"].upper()})

    assert again.status_code == 409
    assert again.json()["code"] == "EMAIL_TAKEN"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "not-an-email"),
        ("password", "short"),
        ("diet", "vegan"),
        ("city", "Gurgaon"),
        ("budget", 0),
        ("address", "   "),
        ("name", "nul\x00byte"),
    ],
)
async def test_invalid_signups_name_the_field(client: AsyncClient, field: str, value: Any) -> None:
    response = await client.post("/api/auth/signup", json=signup_body(**{field: value}))

    assert response.status_code == 422
    assert list(response.json()["details"]) == [field]


async def test_validation_errors_do_not_echo_the_password(client: AsyncClient) -> None:
    response = await client.post("/api/auth/signup", json=signup_body(password="hunter2"))

    assert response.status_code == 422
    assert "hunter2" not in response.text


async def test_tokens_and_passwords_are_stored_hashed(client: AsyncClient, db: Session) -> None:
    body = signup_body()
    token = await signed_up_token(client, **body)

    user = db.scalars(select(User).where(User.email == body["email"])).one()
    stored = db.scalars(select(ApiToken).where(ApiToken.user_id == user.id)).one()

    assert token.startswith("tw_")
    assert stored.token_hash == hash_token(token)
    assert user.password_hash is not None
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash


async def test_login_tokens_last_seven_days(client: AsyncClient, db: Session) -> None:
    token = await signed_up_token(client)

    stored = db.scalars(select(ApiToken).where(ApiToken.token_hash == hash_token(token))).one()

    assert (stored.expires_at - stored.created_at).total_seconds() == pytest.approx(
        7 * 86400, abs=5
    )


@pytest.mark.parametrize(
    "headers",
    [{}, bearer("tw_made_up"), {"Authorization": "tw_no_scheme"}, {"Authorization": "Bearer "}],
)
async def test_missing_or_bad_tokens_are_rejected(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    assert_unauthorized(await client.get("/api/me", headers=headers))


async def test_tokens_in_the_query_string_are_ignored(client: AsyncClient) -> None:
    token = await signed_up_token(client)

    assert_unauthorized(await client.get("/api/me", params={"token": token, "access_token": token}))


@pytest.mark.parametrize("column", ["expires_at", "revoked_at"])
async def test_expired_and_revoked_tokens_stop_working(
    client: AsyncClient, engine: Engine, column: str
) -> None:
    token = await signed_up_token(client)
    with engine.begin() as connection:
        connection.execute(
            update(ApiToken)
            .where(ApiToken.token_hash == hash_token(token))
            .values({column: func.now()})
        )

    assert_unauthorized(await client.get("/api/me", headers=bearer(token)))


async def test_each_token_only_reaches_its_own_user(client: AsyncClient) -> None:
    asha = await signed_up_token(client, name="Asha")
    ravi = await signed_up_token(client, name="Ravi")

    assert (await client.get("/api/me", headers=bearer(asha))).json()["name"] == "Asha"
    assert (await client.get("/api/me", headers=bearer(ravi))).json()["name"] == "Ravi"


def assert_unauthorized(response: Response) -> None:
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["code"] == "UNAUTHORIZED"


async def test_logout_ends_only_this_login(client: AsyncClient) -> None:
    body = signup_body()
    here = bearer(await signed_up_token(client, **body))
    login = {"email": body["email"], "password": PASSWORD}
    elsewhere = bearer((await client.post("/api/auth/login", json=login)).json()["token"])

    assert (await client.post("/api/auth/logout", headers=here)).status_code == 204

    assert (await client.get("/api/me", headers=here)).status_code == 401
    assert (await client.get("/api/me", headers=elsewhere)).status_code == 200
    # Logging out twice, as after a lost answer, isn't an error.
    assert (await client.post("/api/auth/logout", headers=here)).status_code == 204
    assert (await client.post("/api/auth/logout")).status_code == 401
