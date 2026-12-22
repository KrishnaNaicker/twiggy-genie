import re
import secrets

from sqlalchemy import update

from app.db.models import Confirmation
from app.services.context import Context

CONFIRMATION_ID = re.compile(r"cnf_[A-Za-z0-9_-]{32}", re.ASCII)


def new_confirmation_id() -> str:
    return f"cnf_{secrets.token_urlsafe(24)}"


async def revoke_confirmations(ctx: Context) -> None:
    """Kill the user's unused ids, because what they confirmed is no longer what they'd get."""
    await ctx.session.execute(
        update(Confirmation)
        .where(
            Confirmation.user_id == ctx.user.id,
            Confirmation.used_at.is_(None),
            Confirmation.revoked_at.is_(None),
        )
        .values(revoked_at=ctx.now)
    )
