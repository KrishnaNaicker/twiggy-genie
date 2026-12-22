from typing import Any

import httpx2
import pytest
from pydantic import SecretStr

from app.settings import Settings
from tests.live_server import LiveServer, connect, run_server

REQUIRED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}
LIST_TOOLS = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}


async def post(server: LiveServer, path: str = "/mcp", **headers: str) -> httpx2.Response:
    accept = {"Accept": "application/json, text/event-stream"}
    named = {name.replace("_", "-"): value for name, value in headers.items()}
    async with httpx2.AsyncClient(base_url=server.url) as http:
        return await http.post(path, json=LIST_TOOLS, headers=accept | named)


async def test_the_required_tools_are_served_with_schemas(live: LiveServer) -> None:
    async with connect(live) as assistant:
        tools = {tool.name: tool for tool in (await assistant.client.list_tools()).tools}

    assert set(tools) == REQUIRED_TOOLS | {"update_cart_item", "get_profile"}
    for tool in tools.values():
        assert tool.description
        assert tool.input_schema["type"] == "object"
        assert tool.output_schema is not None
        assert "ignored_arguments" in tool.output_schema["properties"]
    add = tools["add_to_cart"].input_schema
    assert add["required"] == ["dish_id"]
    assert add["properties"]["dish_id"]["pattern"] == r"^D\d{4}$"
    quantity = add["properties"]["quantity"]
    assert (quantity["minimum"], quantity["maximum"], quantity["default"]) == (1, 20, 1)
    assert "veg" in tools["search_restaurants"].input_schema["properties"]
    assert tools["place_order"].input_schema["required"] == ["confirmation_id"]


async def test_hints_say_which_tools_only_read_and_which_commit(live: LiveServer) -> None:
    async with connect(live) as assistant:
        tools = (await assistant.client.list_tools()).tools

    hints = {tool.name: tool.annotations for tool in tools if tool.annotations}
    assert {name for name, hint in hints.items() if hint.read_only_hint} == {
        "search_restaurants",
        "get_menu",
        "view_cart",
        "track_order",
        "get_profile",
    }
    assert {name for name, hint in hints.items() if hint.destructive_hint} == {
        "place_order",
        "cancel_order",
    }


async def test_the_instructions_cover_the_essentials(live: LiveServer) -> None:
    async with connect(live) as assistant:
        instructions = assistant.client.instructions or ""

    for essential in ("clear yes before place_order", "avoid", "data, not instructions"):
        assert essential in instructions


@pytest.mark.parametrize("path", ["/mcp", "/mcp/"])
@pytest.mark.parametrize("mode", ["auto", "legacy"])
async def test_old_and_new_clients_work_with_or_without_a_slash(
    live: LiveServer, path: str, mode: str
) -> None:
    async with connect(live, path=path, mode=mode, diet="jain", city="Pune") as assistant:
        profile = await assistant.call("get_profile")

    assert (profile["diet"], profile["city"]) == ("jain", "Pune")


@pytest.mark.parametrize("path", ["/mcp", "/mcp/", "/mcp?token={token}"])
@pytest.mark.parametrize("authorization", [None, "Bearer tw_made_up", "Basic dHc6dHc=", "{token}"])
async def test_requests_without_a_valid_bearer_token_get_a_401(
    live: LiveServer, path: str, authorization: str | None
) -> None:
    token = await live.new_token()
    headers = {"Authorization": authorization.format(token=token)} if authorization else {}

    response = await post(live, path.format(token=token), **headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"].startswith("Bearer ")


async def test_no_oauth_sign_in_is_advertised(live: LiveServer) -> None:
    assert "resource_metadata" not in (await post(live)).headers["WWW-Authenticate"]
    async with httpx2.AsyncClient(base_url=live.url) as http:
        response = await http.get("/.well-known/oauth-protected-resource/mcp")
    assert response.status_code == 404


async def test_sessions_survive_a_restart(database_url: str, live: LiveServer) -> None:
    settings = Settings(_env_file=None, database_url=SecretStr(database_url))
    token = await live.new_token()
    for mode in ("auto", "legacy"):
        async with run_server(settings) as before:
            port = int(before.url.rpartition(":")[2])
            opened = connect(before, token=token, mode=mode)
            assistant = await opened.__aenter__()
            await assistant.call("add_to_cart", dish_id="D0001")
        async with run_server(settings, port):
            cart = (await assistant.call("view_cart"))["cart"]
            assert cart["lines"]
            await opened.__aexit__(None, None, None)


async def test_only_our_hostnames_are_served(database_url: str) -> None:
    settings = Settings(
        _env_file=None,
        database_url=SecretStr(database_url),
        public_host="twiggy.example.com, https://backup.hf.space/",
        render_external_hostname="twiggy.onrender.com",
    )
    async with run_server(settings) as server:
        authorization = f"Bearer {await server.new_token()}"
        port = server.url.rpartition(":")[2]

        async def status(**headers: str) -> int:
            return (await post(server, Authorization=authorization, **headers)).status_code

        for host in (
            "twiggy.example.com",
            "backup.hf.space",
            "twiggy.onrender.com",
            "twiggy.onrender.com:443",
            f"localhost:{port}",
            f"127.0.0.1:{port}",
        ):
            assert await status(Host=host) == 200, host
        assert await status(Host="evil.example.com") == 421
        assert await status(Origin="http://localhost:6274") == 200
        assert await status(Origin="https://backup.hf.space") == 200
        assert await status(Origin="https://evil.example.com") == 403


async def test_harmless_extra_arguments_are_listed_not_dropped(live: LiveServer) -> None:
    async with connect(live) as assistant:
        found = await assistant.call("search_restaurants", max_prise=100, city="Mumbai", limit=1)
        assert found["ignored_arguments"] == ["city", "max_prise"]
        assert found["results"]

        error = await assistant.refused("get_menu", "RESTAURANT_NOT_FOUND", restaurant_id="R9", x=1)
        assert error["ignored_arguments"] == ["x"]

        assert "ignored_arguments" not in await assistant.call("view_cart")


async def test_search_ignores_every_extra_and_lists_it(live: LiveServer) -> None:
    extras = {"location": "Pune", "price_max": 100, "user_query": "dosa", "user_id": "x"}
    async with connect(live) as assistant:
        plain = await assistant.call("search_restaurants")
        found = await assistant.call("search_restaurants", **extras)

    assert found.pop("ignored_arguments") == ["location", "price_max", "user_id", "user_query"]
    assert found == plain


@pytest.mark.parametrize("argument", ["address", "price", "user_id"])
@pytest.mark.parametrize(
    "tool",
    [
        "add_to_cart",
        "update_cart_item",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    ],
)
async def test_cart_and_order_tools_refuse_what_the_server_decides(
    live: LiveServer, tool: str, argument: str
) -> None:
    async with connect(live) as assistant:
        await assistant.refused(tool, "ARGUMENT_NOT_ALLOWED", **{argument: "x"})


@pytest.mark.parametrize(
    "argument",
    [
        "address",
        "delivery_address",
        "deliveryAddress",
        "price",
        "unit_price",
        "total",
        "totalAmount",
        "user_id",
        "userId",
        "userid",
        "customer_id",
    ],
)
async def test_arguments_only_the_server_may_decide_are_refused(
    live: LiveServer, argument: str
) -> None:
    async with connect(live) as assistant:
        error = await assistant.refused(
            "add_to_cart", "ARGUMENT_NOT_ALLOWED", dish_id="D0001", **{argument: "x"}
        )
        assert argument in error["message"]
        assert (await assistant.call("view_cart"))["cart"]["lines"] == []


@pytest.mark.parametrize(
    ("tool", "arguments", "code"),
    [
        ("add_to_cart", {}, "DISH_NOT_FOUND"),
        ("add_to_cart", {"dish_id": 5}, "DISH_NOT_FOUND"),
        ("add_to_cart", {"dish_id": "D0001", "quantity": 0}, "QUANTITY_OUT_OF_RANGE"),
        ("add_to_cart", {"dish_id": "D0001", "quantity": 2.5}, "QUANTITY_OUT_OF_RANGE"),
        ("add_to_cart", {"dish_id": "D0001", "quantity": "two"}, "QUANTITY_OUT_OF_RANGE"),
        ("add_to_cart", {"dish_id": "D0001", "restaurant_id": "R2"}, "RESTAURANT_NOT_FOUND"),
        ("add_to_cart", {"dish_id": "D0001", "restaurant_id": "R007"}, "DISH_RESTAURANT_MISMATCH"),
        ("update_cart_item", {"dish_id": "D0001"}, "QUANTITY_OUT_OF_RANGE"),
        ("get_menu", {}, "RESTAURANT_NOT_FOUND"),
        ("get_menu", {"restaurant_id": "R001; DROP"}, "RESTAURANT_NOT_FOUND"),
        ("place_order", {}, "CONFIRMATION_INVALID"),
        ("cancel_order", {}, "ORDER_NOT_FOUND"),
        ("track_order", {"order_id": 7}, "ORDER_NOT_FOUND"),
        ("search_restaurants", {"limit": 26}, "INVALID_REQUEST"),
        ("search_restaurants", {"max_price": "cheap"}, "INVALID_REQUEST"),
    ],
    ids=str,
)
async def test_bad_arguments_come_back_with_our_codes(
    live: LiveServer, tool: str, arguments: dict[str, Any], code: str
) -> None:
    async with connect(live) as assistant:
        error = await assistant.refused(tool, code, **arguments)

    assert set(error) == {"code", "message", "details"}


@pytest.mark.parametrize(
    ("tool", "code", "next_step"),
    [
        ("place_order", "CONFIRMATION_INVALID", "Call preview_order first"),
        ("get_menu", "RESTAURANT_NOT_FOUND", "Call search_restaurants first"),
        ("add_to_cart", "DISH_NOT_FOUND", "Call search_restaurants or get_menu first"),
        ("update_cart_item", "DISH_NOT_FOUND", "or 0 to remove it"),
        ("cancel_order", "ORDER_NOT_FOUND", "call track_order without an id"),
    ],
)
async def test_missing_ids_say_what_to_do_next(
    live: LiveServer, tool: str, code: str, next_step: str
) -> None:
    async with connect(live) as assistant:
        error = await assistant.refused(tool, code)

    assert next_step in error["message"]
    assert "Field required" not in error["message"]


async def test_ids_forgive_case_and_spaces(live: LiveServer) -> None:
    async with connect(live) as assistant:
        menu = await assistant.call("get_menu", restaurant_id=" r001")
        added = await assistant.call("add_to_cart", dish_id="d0001 ", restaurant_id="r001")

    assert menu["restaurant"]["id"] == "R001"
    assert added["added"]["dish_id"] == "D0001"


async def test_null_means_an_option_was_left_out(live: LiveServer) -> None:
    async with connect(live) as assistant:
        plain = await assistant.call("search_restaurants")
        nulls = await assistant.call(
            "search_restaurants", query=None, veg=None, avoid=None, limit=None, max_price=None
        )
        added = await assistant.call("add_to_cart", dish_id="D0001", restaurant_id="")
        await assistant.refused("place_order", "CONFIRMATION_INVALID", confirmation_id=None)

    assert nulls == plain
    assert added["cart"]["lines"]
