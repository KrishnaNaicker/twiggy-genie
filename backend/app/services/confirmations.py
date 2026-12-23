import re
import secrets

from sqlalchemy import select, update

from app.db.models import Confirmation
from app.domain.errors import RuleError
from app.services.context import Context

CONFIRMATION_ID = re.compile(r"cnf_[A-Za-z0-9_-]{32}", re.ASCII)


def new_confirmation_id() -> str:
    return f"cnf_{secrets.token_urlsafe(24)}"


async def find_usable_confirmation(ctx: Context, confirmation_id: object) -> Confirmation:
    """Lock and return the user's id, or say why it can't be used."""
    confirmation = None
    if isinstance(confirmation_id, str) and CONFIRMATION_ID.fullmatch(confirmation_id):
        confirmation = await ctx.session.scalar(
            select(Confirmation)
            .where(Confirmation.id == confirmation_id, Confirmation.user_id == ctx.user.id)
            .with_for_update()
        )
    if confirmation is None:
        raise RuleError(
            "CONFIRMATION_INVALID",
            "That isn't a confirmation id for this user. Call preview_order, show the user the"
            " preview, and use the confirmation_id it returns once they say yes.",
        )
    if confirmation.used_at is not None:
        raise RuleError(
            "CONFIRMATION_USED",
            f"This id already placed order {confirmation.order_id}. Nothing was ordered again.",
            order_id=confirmation.order_id,
        )
    if confirmation.revoked_at is not None:
        raise stale_confirmation()
    if confirmation.expires_at <= ctx.now:
        raise RuleError(
            "CONFIRMATION_EXPIRED",
            "This id has expired. Call preview_order again and ask the user to confirm again.",
        )
    return confirmation


def stale_confirmation() -> RuleError:
    return RuleError(
        "CONFIRMATION_STALE",
        "The cart, address, allergens or preview changed after this id was issued. Call"
        " preview_order again, show the user the new preview, and ask them to confirm it.",
    )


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
