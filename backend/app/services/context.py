from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.settings import Settings

type Clock = Callable[[], datetime]


def system_clock() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class Context:
    """Who is asking, and when. The web API and the MCP tools both build one from the token."""

    session: AsyncSession
    user: User
    settings: Settings
    now: datetime
