from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.accounts import find_user_by_token
from app.db.models import Confirmation
from app.domain.errors import RuleError
from app.services.context import Context, system_clock
from app.services.ordering import preview_order
from app.services.views import OrderPreview
from tests.shoppers import new_shopper
from tests.test_cart import add, dish_id

type OpenContext = Callable[[dict[str, str]], AbstractAsyncContextManager[Context]]


@pytest.fixture
def open_context(app: FastAPI) -> OpenContext:
    @asynccontextmanager
    async def open_for(headers: dict[str, str]) -> AsyncIterator[Context]:
        async with app.state.sessions() as session:
            token = headers["Authorization"].removeprefix("Bearer ")
            user = await find_user_by_token(session, token)
            assert user is not None
            yield Context(session, user, app.state.settings, now=system_clock())

    return open_for


async def preview(
    open_context: OpenContext, headers: dict[str, str], **options: Any
) -> OrderPreview:
    async with open_context(headers) as ctx:
        return await preview_order(ctx, **options)


async def assert_refused(
    open_context: OpenContext, headers: dict[str, str], code: str, **options: Any
) -> RuleError:
    with pytest.raises(RuleError) as refusal:
        await preview(open_context, headers, **options)
    assert refusal.value.code == code
    return refusal.value


def live_ids(engine: Engine, *ids: str) -> list[str]:
    with Session(engine) as db:
        rows = db.scalars(
            select(Confirmation).where(Confirmation.id.in_(ids), Confirmation.revoked_at.is_(None))
        )
        return [row.id for row in rows]


async def test_preview_shows_the_cart_address_and_checks(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client, allergens=["egg", "sesame"], budget=400)
    await add(client, headers, "D0001")

    shown = await preview(open_context, headers, max_total=350)

    assert shown.total == shown.cart.total == 343
    assert shown.delivery_address == "Bengaluru centre (test address), Bengaluru"
    assert shown.requires_ack == []
    assert shown.unverified_allergens == ["sesame"]
    assert [check.name for check in shown.checks] == [
        "restaurant_open",
        "delivery_area",
        "diet",
        "allergens",
        "address",
        "high_value",
        "budget",
        "max_total",
    ]
    assert all(check.passed for check in shown.checks)


async def test_preview_freezes_what_was_shown(
    client: AsyncClient, open_context: OpenContext, db: Session
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001", quantity=2)

    shown = await preview(open_context, headers, avoid=["peanuts"])

    stored = db.get_one(Confirmation, shown.confirmation_id)
    assert stored.snapshot["cart"] == shown.cart.model_dump(mode="json")
    assert stored.snapshot["address"]["city"] == "Bengaluru"
    assert stored.snapshot["avoid"] == ["peanuts"]
    assert (stored.total, stored.requires_ack) == (686, ["OVER_BUDGET"])


async def test_spending_warnings_are_listed_as_unpassed_checks(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client, budget=500)
    await add(client, headers, "D0001", quantity=6)

    shown = await preview(open_context, headers)

    assert shown.requires_ack == ["HIGH_VALUE", "OVER_BUDGET"]
    assert {check.name for check in shown.checks if not check.passed} == {"high_value", "budget"}


async def test_an_empty_cart_cannot_be_previewed(
    client: AsyncClient, open_context: OpenContext
) -> None:
    await assert_refused(open_context, await new_shopper(client), "CART_EMPTY")


async def test_preview_respects_max_total(client: AsyncClient, open_context: OpenContext) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")

    refusal = await assert_refused(open_context, headers, "OVER_MAX_TOTAL", max_total=342)

    assert refusal.details == {"total": 343, "max_total": 342}
    assert (await preview(open_context, headers, max_total=343)).total == 343


async def test_every_unsafe_line_is_reported(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client)
    for dish in ("D0001", "D0002", "D0003"):
        await add(client, headers, dish)
    await client.patch("/api/me", json={"diet": "veg", "allergens": ["tree nuts"]}, headers=headers)

    refusal = await assert_refused(open_context, headers, "DIET_CONFLICT")

    assert [blocked["dish_id"] for blocked in refusal.details["blocked"]] == ["D0002", "D0003"]


async def test_the_avoid_list_is_checked_like_an_allergy(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0003")

    await assert_refused(open_context, headers, "ALLERGEN_CONFLICT", avoid=["cashews"])

    assert (await preview(open_context, headers, avoid=["kiwi"])).unverified_allergens == ["kiwi"]


async def test_a_cart_from_another_city_cannot_be_previewed(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    await client.patch(
        "/api/me", json={"city": "Chennai", "address": "4 Mount Road"}, headers=headers
    )

    await assert_refused(open_context, headers, "OUT_OF_DELIVERY_AREA")


async def test_a_new_preview_kills_the_old_id(
    client: AsyncClient, open_context: OpenContext, engine: Engine
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")

    first = (await preview(open_context, headers)).confirmation_id
    second = (await preview(open_context, headers)).confirmation_id

    assert live_ids(engine, first, second) == [second]


async def test_a_refused_preview_still_kills_the_old_id(
    client: AsyncClient, open_context: OpenContext, engine: Engine
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    first = (await preview(open_context, headers)).confirmation_id

    await assert_refused(open_context, headers, "OVER_MAX_TOTAL", max_total=1)

    assert live_ids(engine, first) == []


async def test_editing_the_cart_or_address_kills_the_id(
    client: AsyncClient, open_context: OpenContext, engine: Engine
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    edits: list[tuple[str, str, dict[str, Any]]] = [
        ("POST", "/api/cart/items", {"dish_id": "D0004"}),
        ("PUT", "/api/cart/items/D0004", {"quantity": 3}),
        ("PUT", "/api/cart/items/D0004", {"quantity": 0}),
        ("PATCH", "/api/me", {"address": "9 Residency Road"}),
    ]

    for method, path, body in edits:
        shown = (await preview(open_context, headers)).confirmation_id
        assert (await client.request(method, path, json=body, headers=headers)).status_code == 200
        assert live_ids(engine, shown) == [], path


async def test_other_edits_leave_the_id_alone(
    client: AsyncClient, open_context: OpenContext, engine: Engine
) -> None:
    asha, ravi = await new_shopper(client), await new_shopper(client)
    await add(client, asha, "D0001")
    shown = (await preview(open_context, asha)).confirmation_id

    await client.patch("/api/me", json={"budget": 900}, headers=asha)
    await add(client, asha, dish_id("Butter Chicken"))
    await add(client, ravi, "D0001")

    assert live_ids(engine, shown) == [shown]
