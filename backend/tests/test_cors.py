"""Which websites a browser lets read our answers."""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.main import create_app
from app.settings import Settings
from tests.live_server import run_lifespan, run_server
from tests.shoppers import new_shopper

SITE = "https://genie.example.com"


@pytest.fixture
async def browser(settings: Settings) -> AsyncIterator[AsyncClient]:
    app = create_app(settings.model_copy(update={"web_origins": f"{SITE}/, http://localhost:3000"}))
    async with (
        run_lifespan(app),
        AsyncClient(transport=ASGITransport(app), base_url="http://test") as client,
    ):
        yield client


async def ask_first(browser: AsyncClient, origin: str, method: str = "POST") -> dict[str, str]:
    """Send the question a browser asks before a request with a token."""
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": method,
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    return dict((await browser.options("/api/me", headers=headers)).headers)


@pytest.mark.parametrize("origin", [SITE, "http://localhost:3000"])
@pytest.mark.parametrize("method", ["GET", "POST", "PATCH", "PUT"])
async def test_the_website_may_call_the_api(browser: AsyncClient, origin: str, method: str) -> None:
    allowed = await ask_first(browser, origin, method)

    assert allowed["access-control-allow-origin"] == origin
    assert method in allowed["access-control-allow-methods"]
    # The token travels in a header, so cookies are never needed.
    assert "access-control-allow-credentials" not in allowed


async def test_the_website_can_take_a_dish_out_of_the_cart(browser: AsyncClient) -> None:
    headers = await new_shopper(browser) | {"Origin": SITE}
    await browser.post("/api/cart/items", json={"dish_id": "D0001"}, headers=headers)

    emptied = await browser.put("/api/cart/items/D0001", json={"quantity": 0}, headers=headers)

    assert emptied.headers["access-control-allow-origin"] == SITE
    assert emptied.json()["lines"] == []


async def test_methods_the_website_never_uses_stay_closed(browser: AsyncClient) -> None:
    allowed = await ask_first(browser, SITE, "DELETE")
    assert "DELETE" not in allowed["access-control-allow-methods"]


@pytest.mark.parametrize(
    "origin",
    ["https://evil.example.com", f"{SITE}.evil.com", "http://genie.example.com", "null"],
)
async def test_other_websites_may_not(browser: AsyncClient, origin: str) -> None:
    assert "access-control-allow-origin" not in await ask_first(browser, origin)
    answer = await browser.get("/health", headers={"Origin": origin})
    assert "access-control-allow-origin" not in answer.headers


async def test_the_website_can_read_refusals_and_the_servers_time(browser: AsyncClient) -> None:
    refused = await browser.get("/api/me", headers={"Origin": SITE})

    assert refused.status_code == 401
    assert refused.headers["access-control-allow-origin"] == SITE
    assert refused.headers["access-control-expose-headers"] == "Date, Retry-After"


async def test_no_website_is_allowed_by_default(client: AsyncClient) -> None:
    assert "access-control-allow-origin" not in await ask_first(client, SITE)


@pytest.mark.parametrize("origins", ["*", "https://*.vercel.app", "genie.example.com", f"{SITE}/x"])
def test_only_exact_addresses_are_accepted(origins: str) -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate({"database_url": "postgresql://x", "web_origins": origins})


async def test_mcp_still_refuses_browsers_from_the_website(settings: Settings) -> None:
    allowing = settings.model_copy(update={"web_origins": SITE})
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    async with run_server(allowing) as server:
        headers = {
            "Authorization": f"Bearer {await server.new_token()}",
            "Accept": "application/json, text/event-stream",
            "Origin": SITE,
        }
        async with AsyncClient(base_url=server.url, headers=headers) as http:
            assert (await http.post("/mcp", json=call)).status_code == 403
