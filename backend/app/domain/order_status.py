"""An order's progress, worked out from when it was placed and the current time.

Nothing runs in the background, so progress is always consistent and survives restarts.
"""

from datetime import datetime, timedelta
from typing import NamedTuple

ACCEPTED_AFTER = timedelta(seconds=30)
PREPARING_AFTER = timedelta(seconds=90)
CANCELLABLE = {"PLACED", "ACCEPTED"}


class OrderTiming(NamedTuple):
    placed_at: datetime
    prep_minutes: int
    eta_minutes: int
    cancelled_at: datetime | None = None


class Step(NamedTuple):
    status: str
    at: datetime


class Progress(NamedTuple):
    status: str
    timeline: list[Step]
    minutes_remaining: int | None
    cancellable: bool


def order_progress(timing: OrderTiming, now: datetime, speed: float) -> Progress:
    """Describe the order as it stands now, or as it stood when it was cancelled."""
    steps = schedule(timing, speed)
    if timing.cancelled_at is not None:
        reached = steps_reached(steps, timing.cancelled_at)
        timeline = [*reached, Step("CANCELLED", timing.cancelled_at)]
        return Progress("CANCELLED", timeline, minutes_remaining=None, cancellable=False)
    timeline = steps_reached(steps, now)
    status = timeline[-1].status
    remaining = minutes_remaining(timing, delivered_at=steps[-1].at, now=now)
    return Progress(status, timeline, remaining, cancellable=status in CANCELLABLE)


def schedule(timing: OrderTiming, speed: float) -> list[Step]:
    """Accepting takes real time, so there is a fair chance to cancel. The rest is sped up."""
    preparing_at = timing.placed_at + PREPARING_AFTER
    return [
        Step("PLACED", timing.placed_at),
        Step("ACCEPTED", timing.placed_at + ACCEPTED_AFTER),
        Step("PREPARING", preparing_at),
        Step("OUT_FOR_DELIVERY", preparing_at + timedelta(minutes=timing.prep_minutes) / speed),
        Step("DELIVERED", preparing_at + timedelta(minutes=timing.eta_minutes) / speed),
    ]


def steps_reached(steps: list[Step], now: datetime) -> list[Step]:
    placed, *later = steps
    return [placed, *(step for step in later if step.at <= now)]


def minutes_remaining(timing: OrderTiming, *, delivered_at: datetime, now: datetime) -> int:
    """Count the promised minutes down evenly, reaching 0 at the moment of delivery."""
    time_left = min(max(delivered_at - now, timedelta(0)), delivered_at - timing.placed_at)
    # Whole-number division rounds up without the drift floats would add.
    return -(-timing.eta_minutes * time_left // (delivered_at - timing.placed_at))
