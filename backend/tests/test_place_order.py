import asyncio
from collections.abc import Callable, Sequence
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.db.models import Cart, Confirmation, Dish, Order, Restaurant
from app.domain.errors import RuleError
from app.services import ordering
from app.services.context import Context
from app.services.ordering import place_order, preview_order
from app.services.views import PlacedOrder
from tests.shoppers import OpenContext, new_shopper
from tests.test_cart import add, read_cart

type ChangeCatalogue = Callable[[type[Any], str, dict[str, Any]], None]


async def confirm(open_context: OpenContext, headers: dict[str, str], **options: Any) -> str:
    async with open_context(headers) as ctx:
        return (await preview_order(ctx, **options)).confirmation_id


async def place(
    open_context: OpenContext,
    headers: dict[str, str],
    confirmation_id: object,
    acknowledge: Sequence[str] = (),
) -> PlacedOrder:
    async with open_context(headers) as ctx:
        return await place_order(ctx, confirmation_id, acknowledge)


async def assert_refused(
    open_context: OpenContext, headers: dict[str, str], confirmation_id: object, code: str
) -> RuleError:
    with pytest.raises(RuleError) as refusal:
        await place(open_context, headers, confirmation_id)
    assert refusal.value.code == code
    return refusal.value


async def test_an_order_saves_its_lines_address_and_id_together(
    client: AsyncClient, open_context: OpenContext, db: Session
) -> None:
    headers = await new_shopper(client, budget=2000)
    await add(client, headers, "D0001", quantity=2)
    await add(client, headers, "D0004")
    confirmation_id = await confirm(open_context, headers)

    placed = await place(open_context, headers, confirmation_id)

    order = db.get_one(Order, placed.order_id)
    assert order.items == [
        {
            "dish_id": "D0001",
            "name": "Mysore Masala Dosa",
            "quantity": 2,
            "unit_price": 343,
            "line_total": 686,
            "prep_minutes": 10,
        },
        {
            "dish_id": "D0004",
            "name": "Rava Upma",
            "quantity": 1,
            "unit_price": 286,
            "line_total": 286,
            "prep_minutes": db.get_one(Dish, "D0004").prep_minutes,
        },
    ]
    assert order.total == placed.total == 972
    assert order.address["line"] == "Bengaluru centre (test address)"
    assert order.confirmation_id == confirmation_id
    confirmation = db.get_one(Confirmation, confirmation_id)
    assert confirmation.used_at == order.placed_at
    assert confirmation.order_id == order.id
    assert (await read_cart(client, headers))["lines"] == []


async def test_a_failure_part_way_saves_nothing(
    client: AsyncClient, open_context: OpenContext, engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    confirmation_id = await confirm(open_context, headers)

    async def fail_after_writing(ctx: Context, _: Cart) -> None:
        await ctx.session.flush()
        raise RuntimeError("connection lost")

    with monkeypatch.context() as patch:
        patch.setattr(ordering, "empty_cart", fail_after_writing)
        with pytest.raises(RuntimeError):
            await place(open_context, headers, confirmation_id)

    assert orders_for(engine, confirmation_id) == []
    assert len((await read_cart(client, headers))["lines"]) == 1
    await place(open_context, headers, confirmation_id)
    assert len(orders_for(engine, confirmation_id)) == 1


def orders_for(engine: Engine, confirmation_id: str) -> list[str]:
    with Session(engine) as db:
        return list(db.scalars(select(Order.id).where(Order.confirmation_id == confirmation_id)))


async def test_parallel_calls_create_one_order(
    client: AsyncClient, open_context: OpenContext, engine: Engine
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    confirmation_id = await confirm(open_context, headers)

    with Session(engine) as db:
        user_id = db.get_one(Confirmation, confirmation_id).user_id
        db.get_one(Cart, user_id, with_for_update=True)
        calls = [
            asyncio.create_task(place(open_context, headers, confirmation_id)) for _ in range(5)
        ]
        # Let every call reach the locked cart, so they are all in flight together.
        await asyncio.sleep(0.3)
        assert not any(call.done() for call in calls)
        db.rollback()
    outcomes = await asyncio.gather(*calls, return_exceptions=True)

    placed = [outcome for outcome in outcomes if isinstance(outcome, PlacedOrder)]
    refused = [outcome for outcome in outcomes if isinstance(outcome, RuleError)]
    assert orders_for(engine, confirmation_id) == [order.order_id for order in placed]
    assert len(placed) == 1
    assert [refusal.code for refusal in refused] == ["CONFIRMATION_USED"] * 4
    assert refused[0].details == {"order_id": placed[0].order_id}


async def test_a_dish_edit_racing_the_order_cannot_slip_in(
    client: AsyncClient, open_context: OpenContext, engine: Engine
) -> None:
    headers = await new_shopper(client, budget=5000)
    await add(client, headers, "D0001")
    confirmation_id = await confirm(open_context, headers)

    placed, added = await asyncio.gather(
        place(open_context, headers, confirmation_id),
        add(client, headers, "D0004"),
        return_exceptions=True,
    )

    assert not isinstance(added, BaseException)
    if isinstance(placed, PlacedOrder):
        assert placed.total == 343
    else:
        assert isinstance(placed, RuleError)
        assert placed.code == "CONFIRMATION_STALE"


@pytest.mark.parametrize(
    "confirmation_id", [None, "", 5, "cnf_made_up", "cnf_" + "a" * 32, "cnf_\x00"], ids=repr
)
async def test_an_unknown_id_is_invalid(
    client: AsyncClient, open_context: OpenContext, confirmation_id: object
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")

    await assert_refused(open_context, headers, confirmation_id, "CONFIRMATION_INVALID")


async def test_an_id_lasts_five_minutes(client: AsyncClient, open_context: OpenContext) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    async with open_context(headers) as ctx:
        shown = await preview_order(ctx)
    assert shown.expires_at - ctx.now == timedelta(minutes=5)

    async def place_at(seconds: int) -> PlacedOrder:
        async with open_context(headers) as late:
            moment = ctx.now + timedelta(seconds=seconds)
            return await place_order(
                Context(late.session, late.user, late.settings, now=moment), shown.confirmation_id
            )

    with pytest.raises(RuleError) as refusal:
        await place_at(300)
    assert refusal.value.code == "CONFIRMATION_EXPIRED"
    assert (await place_at(299)).total == 343


async def test_a_price_change_after_the_preview_needs_a_new_one(
    client: AsyncClient, open_context: OpenContext, change_catalogue: ChangeCatalogue
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    confirmation_id = await confirm(open_context, headers)

    change_catalogue(Dish, "D0001", {"price": 400})

    await assert_refused(open_context, headers, confirmation_id, "CONFIRMATION_STALE")


async def test_a_restaurant_that_closed_after_the_preview_is_refused(
    client: AsyncClient, open_context: OpenContext, change_catalogue: ChangeCatalogue
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    confirmation_id = await confirm(open_context, headers)

    change_catalogue(Restaurant, "R001", {"is_open": False})

    await assert_refused(open_context, headers, confirmation_id, "RESTAURANT_CLOSED")


async def test_the_avoid_list_from_the_preview_is_checked_again(
    client: AsyncClient, open_context: OpenContext, change_catalogue: ChangeCatalogue
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    confirmation_id = await confirm(open_context, headers, avoid=["peanuts"])

    change_catalogue(Dish, "D0001", {"allergens": ["peanut"]})

    await assert_refused(open_context, headers, confirmation_id, "ALLERGEN_CONFLICT")


async def test_a_refusal_does_not_use_up_the_id(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0004")
    confirmation_id = await confirm(open_context, headers)

    await client.patch("/api/me", json={"allergens": ["cashew"]}, headers=headers)
    await assert_refused(open_context, headers, confirmation_id, "ALLERGEN_CONFLICT")
    await client.patch("/api/me", json={"allergens": []}, headers=headers)

    assert (await place(open_context, headers, confirmation_id)).total == 286


async def test_a_big_order_explains_what_to_acknowledge(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client, budget=500)
    await add(client, headers, "D0001", quantity=7)
    confirmation_id = await confirm(open_context, headers)

    refusal = await assert_refused(open_context, headers, confirmation_id, "ACK_REQUIRED")
    assert refusal.message == (
        "Nothing was ordered. The total is ₹2,401, which is above the ₹2,000 limit and above the"
        " user's ₹500 budget. Tell the user this and get a clear yes to it first. Then call"
        ' place_order again with the same confirmation_id and acknowledge: ["HIGH_VALUE",'
        ' "OVER_BUDGET"].'
    )
    assert refusal.details == {
        "total": 2401,
        "high_value_limit": 2000,
        "budget": 500,
        "acknowledge": ["HIGH_VALUE", "OVER_BUDGET"],
    }

    with pytest.raises(RuleError):
        await place(open_context, headers, confirmation_id, ["HIGH_VALUE"])
    placed = await place(open_context, headers, confirmation_id, ["OVER_BUDGET", "HIGH_VALUE"])
    assert placed.total == 2401


async def test_a_lower_budget_after_the_preview_needs_a_yes(
    client: AsyncClient, open_context: OpenContext
) -> None:
    headers = await new_shopper(client)
    await add(client, headers, "D0001")
    confirmation_id = await confirm(open_context, headers)

    await client.patch("/api/me", json={"budget": 300}, headers=headers)

    refusal = await assert_refused(open_context, headers, confirmation_id, "ACK_REQUIRED")
    assert refusal.details["acknowledge"] == ["OVER_BUDGET"]
