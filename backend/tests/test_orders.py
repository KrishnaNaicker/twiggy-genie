import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx import AsyncClient, Response
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.db.models import ApiToken, Confirmation, Order
from app.security import hash_token
from tests.shoppers import new_shopper

PREP_MINUTES = 20
ETA_MINUTES = 45


def user_id(db: Session, headers: dict[str, str]) -> UUID:
    token = headers["Authorization"].removeprefix("Bearer ")
    return db.scalars(
        select(ApiToken.user_id).where(ApiToken.token_hash == hash_token(token))
    ).one()


def insert_order(engine: Engine, headers: dict[str, str], *, seconds_ago: float = 0) -> str:
    """Write an order straight to the database, since no route may create one."""
    order_id, confirmation_id = f"ORD-{uuid4().hex}", f"cnf_{uuid4().hex}"
    now = datetime.now(UTC)
    with Session(engine) as db, db.begin():
        owner = user_id(db, headers)
        db.add(
            Confirmation(
                id=confirmation_id,
                user_id=owner,
                cart_hash="",
                snapshot={},
                total=343,
                expires_at=now,
            )
        )
        db.flush()
        db.add(
            Order(
                id=order_id,
                user_id=owner,
                restaurant_id="R001",
                items=[
                    {
                        "dish_id": "D0001",
                        "name": "Dosa",
                        "quantity": 1,
                        "line_total": 243,
                        "prep_minutes": 5,
                    },
                    {
                        "dish_id": "D0004",
                        "name": "Upma",
                        "quantity": 2,
                        "line_total": 100,
                        "prep_minutes": PREP_MINUTES,
                    },
                ],
                total=343,
                address={"line": "12 MG Road", "city": "Bengaluru"},
                eta_minutes=ETA_MINUTES,
                placed_at=now - timedelta(seconds=seconds_ago),
                confirmation_id=confirmation_id,
            )
        )
    return order_id


async def track(client: AsyncClient, headers: dict[str, str], order_id: str) -> Response:
    return await client.get(f"/api/orders/{order_id}", headers=headers)


async def cancel(client: AsyncClient, headers: dict[str, str], order_id: str) -> Response:
    return await client.post(f"/api/orders/{order_id}/cancel", headers=headers)


# 90 s of real time, then prep and travel at 15 times normal speed.
@pytest.mark.parametrize(
    ("seconds_ago", "status", "cancellable"),
    [
        (0, "PLACED", True),
        (40, "ACCEPTED", True),
        (100, "PREPARING", False),
        (180, "OUT_FOR_DELIVERY", False),
        (280, "DELIVERED", False),
    ],
)
async def test_tracking_follows_the_clock(
    client: AsyncClient, engine: Engine, seconds_ago: int, status: str, cancellable: bool
) -> None:
    headers = await new_shopper(client)
    order_id = insert_order(engine, headers, seconds_ago=seconds_ago)

    order = (await track(client, headers, order_id)).json()

    assert (order["order_id"], order["status"]) == (order_id, status)
    assert order["timeline"][-1]["status"] == status
    assert order["cancellable"] is cancellable
    assert order["eta_minutes"] == ETA_MINUTES
    assert (order["minutes_remaining"] == 0) is (status == "DELIVERED")


async def test_tracking_without_an_id_finds_the_latest_order(
    client: AsyncClient, engine: Engine
) -> None:
    headers = await new_shopper(client)
    insert_order(engine, headers, seconds_ago=600)
    latest = insert_order(engine, headers, seconds_ago=10)
    insert_order(engine, headers, seconds_ago=300)

    assert (await track(client, headers, "latest")).json()["order_id"] == latest


async def test_tracking_with_no_orders_says_so(client: AsyncClient) -> None:
    response = await track(client, await new_shopper(client), "latest")

    assert (response.status_code, response.json()["code"]) == (404, "ORDER_NOT_FOUND")


@pytest.mark.parametrize("seconds_ago", [0, 40])
async def test_orders_can_be_cancelled_before_preparation(
    client: AsyncClient, engine: Engine, seconds_ago: int
) -> None:
    headers = await new_shopper(client)
    order_id = insert_order(engine, headers, seconds_ago=seconds_ago)

    response = await cancel(client, headers, order_id)

    assert response.json() == {"order_id": order_id, "status": "CANCELLED"}
    tracked = (await track(client, headers, order_id)).json()
    assert tracked["status"] == tracked["timeline"][-1]["status"] == "CANCELLED"
    assert tracked["minutes_remaining"] is None


@pytest.mark.parametrize(
    ("seconds_ago", "status"),
    [(100, "PREPARING"), (180, "OUT_FOR_DELIVERY"), (280, "DELIVERED")],
)
async def test_orders_cannot_be_cancelled_once_preparing(
    client: AsyncClient, engine: Engine, seconds_ago: int, status: str
) -> None:
    headers = await new_shopper(client)
    order_id = insert_order(engine, headers, seconds_ago=seconds_ago)

    response = await cancel(client, headers, order_id)

    assert (response.status_code, response.json()["code"]) == (409, "CANCEL_NOT_ALLOWED")
    assert response.json()["details"] == {"status": status}
    assert (await track(client, headers, order_id)).json()["status"] == status


async def test_only_one_of_two_cancellations_succeeds(client: AsyncClient, engine: Engine) -> None:
    headers = await new_shopper(client)
    order_id = insert_order(engine, headers)

    with Session(engine) as db:
        db.get(Order, order_id, with_for_update=True)
        cancellations = [asyncio.create_task(cancel(client, headers, order_id)) for _ in range(2)]
        # Give both requests time to reach the locked row, so neither can finish first.
        await asyncio.sleep(0.3)
        assert not any(cancellation.done() for cancellation in cancellations)
        db.rollback()
    responses = await asyncio.gather(*cancellations)

    refused = next(response for response in responses if response.status_code == 409)
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert refused.json()["details"] == {"status": "CANCELLED"}


async def test_another_users_order_does_not_exist(client: AsyncClient, engine: Engine) -> None:
    owner, stranger = await new_shopper(client), await new_shopper(client)
    order_id = insert_order(engine, owner)

    for response in (
        await track(client, stranger, order_id),
        await cancel(client, stranger, order_id),
        await track(client, stranger, "latest"),
    ):
        assert (response.status_code, response.json()["code"]) == (404, "ORDER_NOT_FOUND")
    assert (await track(client, owner, order_id)).json()["status"] == "PLACED"


@pytest.mark.parametrize("order_id", ["ORD-unknown", "ORD-", "1 OR 1=1", "%00"])
async def test_unknown_order_ids_are_not_found(client: AsyncClient, order_id: str) -> None:
    headers = await new_shopper(client)

    for response in (
        await track(client, headers, order_id),
        await cancel(client, headers, order_id),
    ):
        assert (response.status_code, response.json()["code"]) == (404, "ORDER_NOT_FOUND")


async def test_no_shop_route_creates_an_order(
    client: AsyncClient, app: FastAPI, db: Session
) -> None:
    headers = await new_shopper(client)
    await client.post("/api/cart/items", json={"dish_id": "D0001"}, headers=headers)
    before = db.scalar(select(func.count()).select_from(Order))

    for path in ("/api/orders", "/api/orders/latest", "/api/orders/ORD-new"):
        for method in ("POST", "PUT", "PATCH"):
            response = await client.request(method, path, json={}, headers=headers)
            assert response.status_code in {404, 405}

    assert db.scalar(select(func.count()).select_from(Order)) == before
    writes = {
        f"{method.upper()} {path}"
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if method != "get" and not path.startswith("/api/genie/")
    }
    assert writes == {
        "POST /api/auth/signup",
        "POST /api/auth/login",
        "POST /api/auth/logout",
        "POST /api/eval/token",
        "PATCH /api/me",
        "POST /api/cart/items",
        "PUT /api/cart/items/{dish_id}",
        "POST /api/orders/{order_id}/cancel",
    }


async def test_past_orders_are_listed_newest_first(client: AsyncClient, engine: Engine) -> None:
    headers, stranger = await new_shopper(client), await new_shopper(client)
    assert (await client.get("/api/orders", headers=headers)).json() == []
    old = insert_order(engine, headers, seconds_ago=3600)
    new = insert_order(engine, headers)
    insert_order(engine, stranger)

    latest, earlier = (await client.get("/api/orders", headers=headers)).json()

    assert (earlier["order_id"], earlier["status"], earlier["cancellable"]) == (
        old,
        "DELIVERED",
        False,
    )
    assert datetime.fromisoformat(latest.pop("placed_at")) <= datetime.now(UTC)
    assert latest == {
        "order_id": new,
        "restaurant_name": "Chaat Hub 1",
        "lines": [
            {"name": "Dosa", "quantity": 1, "line_total": 243},
            {"name": "Upma", "quantity": 2, "line_total": 100},
        ],
        "total": 343,
        "delivery_address": "12 MG Road, Bengaluru",
        "status": "PLACED",
        "minutes_remaining": ETA_MINUTES,
        "cancellable": True,
    }


async def test_only_the_latest_orders_are_listed(client: AsyncClient, engine: Engine) -> None:
    headers = await new_shopper(client)
    for age in range(22):
        insert_order(engine, headers, seconds_ago=age)
    assert len((await client.get("/api/orders", headers=headers)).json()) == 20
