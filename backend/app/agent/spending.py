"""Daily limits on what the model may cost, per user, per IP address and for the whole site."""

from datetime import datetime, timedelta, timezone
from typing import Literal, NamedTuple

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import ModelSpend
from app.services.context import Clock

INDIA = timezone(timedelta(hours=5, minutes=30))
MICRO_USD = 1_000_000

type Owner = Literal["user", "ip", "site"]


class DailyLimit(NamedTuple):
    owner: Owner
    key: str
    usd: float

    @property
    def scope(self) -> str:
        return f"{self.owner}:{self.key}"


class DailyLimitReached(Exception):
    def __init__(self, owner: Owner) -> None:
        super().__init__(owner)
        self.owner = owner


class Spending:
    def __init__(self, sessions: async_sessionmaker[AsyncSession], clock: Clock) -> None:
        self.sessions = sessions
        self.clock = clock

    async def reserve(self, limits: list[DailyLimit], usd: float) -> datetime:
        """Set money aside before a model call, so calls made at once can't all slip under a limit.

        Returns when it was reserved, which settle() needs to correct the same day's totals.
        """
        now = self.clock()
        async with self.sessions() as session:
            totals = await self.add(session, limits, usd, now)
            for limit in limits:
                if totals[limit.scope] > round(limit.usd * MICRO_USD):
                    await session.rollback()
                    raise DailyLimitReached(limit.owner)
            await session.commit()
        return now

    async def settle(
        self, limits: list[DailyLimit], *, reserved: float, actual: float, at: datetime
    ) -> None:
        """Replace what was set aside with what the call really cost."""
        async with self.sessions() as session:
            await self.add(session, limits, actual - reserved, at)
            await session.commit()

    async def add(
        self, session: AsyncSession, limits: list[DailyLimit], usd: float, at: datetime
    ) -> dict[str, int]:
        today = at.astimezone(INDIA).date()
        # IP addresses are personal data, so they are only kept for the day they are needed.
        await session.execute(
            delete(ModelSpend).where(ModelSpend.scope.startswith("ip:"), ModelSpend.day < today)
        )
        # Every caller locks the rows in the same order, so two of them can't block each other.
        scopes = sorted(limit.scope for limit in limits)
        amount = round(usd * MICRO_USD)
        entry = insert(ModelSpend).values(
            [{"day": today, "scope": scope, "micro_usd": amount} for scope in scopes]
        )
        rows = await session.execute(
            entry.on_conflict_do_update(
                index_elements=[ModelSpend.day, ModelSpend.scope],
                set_={"micro_usd": ModelSpend.micro_usd + entry.excluded.micro_usd},
            ).returning(ModelSpend.scope, ModelSpend.micro_usd)
        )
        return {scope: total for scope, total in rows}
