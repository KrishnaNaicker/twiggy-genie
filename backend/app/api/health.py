from fastapi import APIRouter
from sqlalchemy import text

from app.api.dependencies import Session

router = APIRouter()


@router.get("/health")
async def health(session: Session) -> dict[str, str]:
    # Touching the database keeps Supabase's free tier from pausing the project.
    await session.execute(text("select 1"))
    return {"status": "ok"}
