from fastapi import APIRouter

from app.api.dependencies import CurrentContext
from app.services import catalogue
from app.services.views import Menu

router = APIRouter(prefix="/api/restaurants")


@router.get("/{restaurant_id}/menu")
async def get_menu(ctx: CurrentContext, restaurant_id: str) -> Menu:
    return await catalogue.get_menu(ctx, restaurant_id)
