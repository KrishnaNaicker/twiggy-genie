from datetime import UTC, datetime, timedelta
from itertools import pairwise

import pytest

from app.domain.order_status import OrderTiming, order_progress

PLACED_AT = datetime(2026, 12, 22, 12, 0, tzinfo=UTC)
SPEED = 15
ORDER = OrderTiming(PLACED_AT, prep_minutes=20, eta_minutes=45)
DELIVERED_AFTER = 90 + 45 * 60 // SPEED
LIFECYCLE = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


def after(seconds: float) -> datetime:
    return PLACED_AT + timedelta(seconds=seconds)


@pytest.mark.parametrize(
    ("seconds", "status"),
    [
        (-5, "PLACED"),
        (0, "PLACED"),
        (29, "PLACED"),
        (30, "ACCEPTED"),
        (89, "ACCEPTED"),
        (90, "PREPARING"),
        (169, "PREPARING"),
        (170, "OUT_FOR_DELIVERY"),
        (269, "OUT_FOR_DELIVERY"),
        (270, "DELIVERED"),
        (86400, "DELIVERED"),
    ],
)
def test_status_at_each_boundary(seconds: int, status: str) -> None:
    assert order_progress(ORDER, after(seconds), SPEED).status == status


@pytest.mark.parametrize(
    ("prep", "eta"), [(10, 16), (30, 36), (10, 52), (30, 72)], ids=lambda minutes: f"{minutes}m"
)
def test_lifecycle_monotonic(prep: int, eta: int) -> None:
    timing = OrderTiming(PLACED_AT, prep, eta)
    seen = [order_progress(timing, after(second), SPEED) for second in range(500)]

    positions = [LIFECYCLE.index(progress.status) for progress in seen]
    assert positions == sorted(positions)
    assert set(positions) == set(range(5))
    times = [step.at for step in seen[-1].timeline]
    assert [step.status for step in seen[-1].timeline] == LIFECYCLE
    assert times == sorted(set(times))


@pytest.mark.parametrize(("prep", "eta"), [(10, 16), (20, 45), (30, 72)])
def test_minutes_remaining_counts_down_to_zero_at_delivery(prep: int, eta: int) -> None:
    timing = OrderTiming(PLACED_AT, prep, eta)
    delivered_after = 90 + eta * 60 // SPEED
    minutes = [
        order_progress(timing, after(second), SPEED).minutes_remaining
        for second in range(delivered_after + 1)
    ]
    counted = [minute for minute in minutes if minute is not None]

    assert counted[0] == eta
    assert {before - then for before, then in pairwise(counted)} == {0, 1}
    assert counted[-2] == 1
    assert counted[-1] == 0


def test_minutes_remaining_stays_within_the_promise() -> None:
    assert order_progress(ORDER, after(-60), SPEED).minutes_remaining == 45
    assert order_progress(ORDER, after(DELIVERED_AFTER + 60), SPEED).minutes_remaining == 0


def test_an_order_can_be_cancelled_until_preparation_starts() -> None:
    assert order_progress(ORDER, after(89), SPEED).cancellable
    assert not order_progress(ORDER, after(90), SPEED).cancellable


def test_a_cancelled_order_freezes() -> None:
    cancelled = ORDER._replace(cancelled_at=after(45))

    progress = order_progress(cancelled, after(5000), SPEED)

    assert [step.status for step in progress.timeline] == ["PLACED", "ACCEPTED", "CANCELLED"]
    assert (progress.status, progress.minutes_remaining) == ("CANCELLED", None)
    assert not progress.cancellable
