import asyncio
import threading
import time
from typing import Any

import pytest
from argon2.exceptions import VerifyMismatchError
from fastapi import FastAPI
from httpx import AsyncClient, Response

from app import security
from app.settings import Settings
from tests.test_auth import signup_body

SIGNUPS = 3
LOGINS = 6
LOGINS_PER_EMAIL = 2


@pytest.fixture
def settings(settings: Settings) -> Settings:
    return settings.model_copy(
        update={
            "signups_per_minute": SIGNUPS,
            "logins_per_minute": LOGINS,
            "logins_per_email_per_minute": LOGINS_PER_EMAIL,
            "client_ip_header": "CF-Connecting-IP",
        }
    )


async def log_in(client: AsyncClient, email: str, ip: str = "203.0.113.5") -> Response:
    return await client.post(
        "/api/auth/login",
        json={"email": email, "password": "not the password"},
        headers={"CF-Connecting-IP": ip},
    )


async def test_signups_are_limited_per_ip(client: AsyncClient) -> None:
    async def sign_up(ip: str) -> int:
        response = await client.post(
            "/api/auth/signup", json=signup_body(), headers={"CF-Connecting-IP": ip}
        )
        return response.status_code

    assert [await sign_up("203.0.113.5") for _ in range(SIGNUPS + 1)] == [201] * SIGNUPS + [429]
    assert await sign_up("203.0.113.6") == 201


async def test_logins_are_limited_per_ip(client: AsyncClient) -> None:
    attempts = [await log_in(client, f"user{i}@example.com") for i in range(LOGINS + 1)]

    assert [attempt.status_code for attempt in attempts] == [401] * LOGINS + [429]
    assert (await log_in(client, "user@example.com", ip="203.0.113.6")).status_code == 401


async def test_logins_are_limited_per_email_across_ips(client: AsyncClient) -> None:
    emails = ["asha@example.com", "ASHA@example.com", "asha@EXAMPLE.com"]

    attempts = [
        await log_in(client, email, ip=f"203.0.113.{i}") for i, email in enumerate(emails, start=1)
    ]

    assert [attempt.status_code for attempt in attempts] == [401] * LOGINS_PER_EMAIL + [429]
    assert (await log_in(client, "ravi@example.com")).status_code == 401


def test_default_limits() -> None:
    defaults = {name: field.default for name, field in Settings.model_fields.items()}

    assert defaults["signups_per_minute"] == 10
    assert defaults["logins_per_minute"] == 20
    assert defaults["logins_per_email_per_minute"] == 5


async def test_queued_logins_hash_two_at_a_time_without_holding_connections(
    app: FastAPI, client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    pool: Any = app.state.sessions.kw["bind"].sync_engine.pool
    hasher = RecordingHasher(pool)
    monkeypatch.setattr(security, "PASSWORD_HASHER", hasher)

    await asyncio.gather(*(log_in(client, f"user{i}@example.com") for i in range(LOGINS)))

    assert hasher.calls == LOGINS
    assert hasher.most_running == 2
    assert hasher.connections_during_last_hash == 0


class RecordingHasher:
    def __init__(self, pool: Any) -> None:
        self.pool = pool
        self.lock = threading.Lock()
        self.running = 0
        self.most_running = 0
        self.calls = 0
        self.connections_during_last_hash = -1

    def verify(self, _hash: str, _password: str) -> bool:
        with self.lock:
            self.calls += 1
            self.running += 1
            self.most_running = max(self.most_running, self.running)
        time.sleep(0.05)
        with self.lock:
            self.running -= 1
            self.connections_during_last_hash = self.pool.checkedout()
        raise VerifyMismatchError
