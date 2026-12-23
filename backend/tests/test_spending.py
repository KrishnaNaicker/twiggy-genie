import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.spending import DailyLimit, DailyLimitReached, Spending
from app.db.models import ModelSpend

MORNING = datetime(2026, 12, 23, 6, tzinfo=UTC)
JUST_AFTER_MIDNIGHT_IN_INDIA = datetime(2026, 12, 23, 18, 31, tzinfo=UTC)


class Clock:
    now = MORNING

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def spending(app: FastAPI, clock: Clock) -> Spending:
    return Spending(app.state.sessions, clock)


def limits(user: float = 0.5, ip: float = 1, site: float = 3) -> list[DailyLimit]:
    """Fresh keys, so that tests can't use up each other's allowance."""
    return [
        DailyLimit("user", str(uuid4()), user),
        DailyLimit("ip", str(uuid4()), ip),
        DailyLimit("site", str(uuid4()), site),
    ]


@pytest.mark.parametrize("owner", ["user", "ip", "site"])
async def test_each_limit_stops_the_next_call(spending: Spending, owner: str) -> None:
    allowed = limits(**{owner: 0.1})
    await spending.reserve(allowed, 0.06)

    with pytest.raises(DailyLimitReached) as reached:
        await spending.reserve(allowed, 0.06)

    assert reached.value.owner == owner


async def test_a_refused_call_costs_nothing(spending: Spending) -> None:
    allowed = limits(user=0.1)
    for _ in range(3):
        with pytest.raises(DailyLimitReached):
            await spending.reserve(allowed, 0.2)

    await spending.reserve(allowed, 0.1)


async def test_settling_frees_what_was_not_used(spending: Spending) -> None:
    allowed = limits(user=0.1)
    at = await spending.reserve(allowed, 0.1)
    await spending.settle(allowed, reserved=0.1, actual=0.02, at=at)

    await spending.reserve(allowed, 0.08)
    with pytest.raises(DailyLimitReached):
        await spending.reserve(allowed, 0.01)


async def test_calls_made_at_once_cannot_all_slip_through(spending: Spending) -> None:
    allowed = limits(site=0.1)

    results = await asyncio.gather(
        *(spending.reserve(allowed, 0.04) for _ in range(8)), return_exceptions=True
    )

    assert sum(isinstance(result, datetime) for result in results) == 2


async def test_limits_reset_at_midnight_in_india(spending: Spending, clock: Clock) -> None:
    allowed = limits(user=0.1)
    await spending.reserve(allowed, 0.1)

    clock.now = JUST_AFTER_MIDNIGHT_IN_INDIA

    await spending.reserve(allowed, 0.1)


async def test_ip_addresses_are_forgotten_the_next_day(
    spending: Spending, clock: Clock, db: Session
) -> None:
    allowed = limits()
    await spending.reserve(allowed, 0.01)
    clock.now = JUST_AFTER_MIDNIGHT_IN_INDIA
    await spending.reserve(limits(), 0.01)

    left = db.scalars(
        select(ModelSpend.scope).where(ModelSpend.scope.in_([limit.scope for limit in allowed]))
    ).all()

    assert sorted(scope.split(":")[0] for scope in left) == ["site", "user"]
