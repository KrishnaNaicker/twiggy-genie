from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import CurrentContext
from app.services import catalogue, search
from app.services.views import Menu, SearchFilters, SearchResults

router = APIRouter(prefix="/api/restaurants")


@router.get("")
async def search_restaurants(
    ctx: CurrentContext, filters: Annotated[SearchFilters, Query()]
) -> SearchResults:
    return await search.search_restaurants(ctx, filters)


@router.get("/{restaurant_id}/menu")
async def get_menu(ctx: CurrentContext, restaurant_id: str) -> Menu:
    return await catalogue.get_menu(ctx, restaurant_id)
