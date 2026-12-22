from collections.abc import Mapping
from typing import Any

from app.accounts import change_profile
from app.db.models import User
from app.services.confirmations import revoke_confirmations
from app.services.context import Context
from app.services.views import ProfileView


async def update_profile(ctx: Context, changes: Mapping[str, Any]) -> None:
    old_address = (ctx.user.address_line, ctx.user.city)
    change_profile(ctx.user, changes)
    if (ctx.user.address_line, ctx.user.city) != old_address:
        await revoke_confirmations(ctx)
    await ctx.session.commit()


def describe_profile(user: User) -> ProfileView:
    return ProfileView(
        diet=user.diet,
        allergens=user.allergens + user.custom_allergens,
        budget=user.budget,
        city=user.city,
        address=user.address_line,
    )
