from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import suppress

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response

from app.__main__ import server_config
from app.api.errors import ApiError
from app.api.rate_limit import RateLimiter
from app.main import create_app
from app.settings import Settings
from tests.shoppers import stop_rate_limit_clock

PROXY = "10.0.0.7"
VISITOR = "203.0.113.5"
OTHER_VISITOR = "203.0.113.6"
LIMIT = 2


@pytest.fixture
def settings(settings: Settings) -> Settings:
    return settings.model_copy(
        update={"eval_tokens_per_minute": LIMIT, "client_ip_header": "CF-Connecting-IP"}
    )


@pytest.fixture
async def proxied(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """A client whose every request reaches the app from the same proxy address."""
    transport = ASGITransport(app, client=(PROXY, 443))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def request_token(client: AsyncClient, *headers: tuple[str, str]) -> Response:
    return await client.post(
        "/api/eval/token", json={"diet": "veg", "city": "Pune"}, headers=list(headers)
    )


def test_sixty_requests_a_minute_is_the_default() -> None:
    assert Settings.model_fields["eval_tokens_per_minute"].default == 60


async def test_visitors_behind_the_proxy_are_counted_separately(proxied: AsyncClient) -> None:
    for _ in range(LIMIT):
        assert (await request_token(proxied, ("CF-Connecting-IP", VISITOR))).status_code == 200

    blocked = await request_token(proxied, ("CF-Connecting-IP", VISITOR))
    other = await request_token(proxied, ("CF-Connecting-IP", OTHER_VISITOR))

    assert blocked.status_code == 429
    assert blocked.json()["code"] == "RATE_LIMITED"
    assert 1 <= int(blocked.headers["Retry-After"]) <= 60
    assert other.status_code == 200


async def test_spoofed_forwarding_headers_do_not_reset_the_limit(proxied: AsyncClient) -> None:
    statuses = [
        (
            await request_token(
                proxied,
                ("CF-Connecting-IP", VISITOR),
                ("X-Forwarded-For", f"198.51.100.{attempt}"),
                ("X-Real-IP", f"198.51.100.{attempt}"),
                ("Forwarded", f"for=198.51.100.{attempt}"),
            )
        ).status_code
        for attempt in range(LIMIT + 1)
    ]

    assert statuses == [200] * LIMIT + [429]


@pytest.mark.parametrize(
    "headers",
    [
        lambda attempt: [("CF-Connecting-IP", f"not-an-ip-{attempt}")],
        lambda attempt: [("CF-Connecting-IP", f"198.51.100.{attempt}, 203.0.113.5")],
        lambda attempt: [
            ("CF-Connecting-IP", f"198.51.100.{attempt}"),
            ("CF-Connecting-IP", VISITOR),
        ],
        lambda _: [],
    ],
    ids=["garbage", "list", "repeated", "missing"],
)
async def test_an_unusable_header_falls_back_to_the_proxy_address(
    proxied: AsyncClient, headers: Callable[[int], list[tuple[str, str]]]
) -> None:
    statuses = [
        (await request_token(proxied, *headers(attempt))).status_code
        for attempt in range(LIMIT + 1)
    ]

    assert statuses == [200] * LIMIT + [429]


async def test_the_server_does_not_take_the_peer_address_from_x_forwarded_for(
    app: FastAPI,
) -> None:
    config = server_config(app, port=8000)
    config.load()
    transport = ASGITransport(config.loaded_app, client=("127.0.0.1", 443))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        statuses = [
            (await request_token(client, ("X-Forwarded-For", f"198.51.100.{attempt}"))).status_code
            for attempt in range(LIMIT + 1)
        ]

    assert statuses == [200] * LIMIT + [429]


async def test_the_header_is_ignored_unless_configured(settings: Settings) -> None:
    app = create_app(settings.model_copy(update={"client_ip_header": None}))
    stop_rate_limit_clock(app)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app), base_url="http://test") as client,
    ):
        statuses = [
            (await request_token(client, ("CF-Connecting-IP", f"198.51.100.{attempt}"))).status_code
            for attempt in range(LIMIT + 1)
        ]

    assert statuses == [200] * LIMIT + [429]


async def test_addresses_in_one_ipv6_network_share_a_limit(proxied: AsyncClient) -> None:
    statuses = [
        (await request_token(proxied, ("CF-Connecting-IP", f"2001:db8::{host}"))).status_code
        for host in range(1, LIMIT + 2)
    ]

    assert statuses == [200] * LIMIT + [429]


class ManualClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def count_allowed(limiter: RateLimiter, clock: ManualClock, times: Iterable[float]) -> int:
    allowed = 0
    for clock.now in times:
        with suppress(ApiError):
            limiter.check("a")
            allowed += 1
    return allowed


@pytest.mark.parametrize("start", [0, 30, 55, 57.4, 58, 59.9])
def test_a_burst_across_the_minute_gets_one_allowance(start: float) -> None:
    clock = ManualClock()
    limiter = RateLimiter(limit=20, clock=clock)

    burst = [start + 0.22 * attempt for attempt in range(40)]

    assert count_allowed(limiter, clock, burst) == 20


def test_no_sixty_seconds_ever_holds_more_than_the_limit() -> None:
    clock = ManualClock()
    limiter = RateLimiter(limit=5, clock=clock)
    allowed: list[float] = []

    for second in range(600):
        clock.now = float(second)
        with suppress(ApiError):
            limiter.check("a")
            allowed.append(clock.now)

    assert len(allowed) == 50
    assert all(sixth - first >= 60 for first, sixth in zip(allowed, allowed[5:], strict=False))


def test_each_request_is_forgotten_sixty_seconds_after_it_was_made() -> None:
    clock = ManualClock()
    limiter = RateLimiter(limit=2, clock=clock)
    limiter.check("a")
    clock.now = 45
    limiter.check("a")

    clock.now = 50.5
    with pytest.raises(ApiError) as refusal:
        limiter.check("a")
    assert refusal.value.headers == {"Retry-After": "10"}

    clock.now = 60
    limiter.check("a")
    with pytest.raises(ApiError):
        limiter.check("a")


def test_memory_holds_only_recent_callers_and_allowed_requests() -> None:
    clock = ManualClock()
    limiter = RateLimiter(limit=3, clock=clock)
    for visitor in range(1000):
        limiter.check(f"visitor-{visitor}")
    count_allowed(limiter, clock, [1.0] * 500)
    assert len(limiter.allowed["a"]) == 3

    clock.now = 61.5
    limiter.check("someone new")

    assert list(limiter.allowed) == ["someone new"]
