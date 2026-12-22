from fastapi import APIRouter

from app.accounts import build_user, issue_token
from app.api.dependencies import AppSettings, Session
from app.api.schemas import ProfileInput, TokenResponse

router = APIRouter(prefix="/api/eval")


@router.post("/token")
async def create_eval_token(
    body: ProfileInput, session: Session, settings: AppSettings
) -> TokenResponse:
    user = build_user(
        name="Eval user",
        diet=body.diet,
        allergens=body.allergens,
        budget=body.budget,
        city=body.city,
        address_line=f"{body.city} centre (test address)",
    )
    user.is_eval = True
    session.add(user)
    token = await issue_token(session, user, label="eval", days=settings.eval_token_days)
    await session.commit()
    return TokenResponse(token=token)
