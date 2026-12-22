from fastapi import APIRouter, Depends, Request

from app.accounts import build_user, issue_token
from app.api.dependencies import AppSettings, Session
from app.api.errors import ApiError
from app.api.rate_limit import client_key
from app.api.schemas import ProfileInput, TokenResponse

router = APIRouter(prefix="/api/eval")


def limit_token_requests(request: Request, settings: AppSettings) -> None:
    key = client_key(request, settings.client_ip_header)
    retry_after = request.app.state.eval_token_limiter.retry_after(key)
    if retry_after is not None:
        raise ApiError(
            429,
            "RATE_LIMITED",
            f"Too many tokens requested. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )


@router.post("/token", dependencies=[Depends(limit_token_requests)])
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
