from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.errors import RuleError

RULE_STATUS = {
    "RESTAURANT_NOT_FOUND": 404,
    "DISH_NOT_FOUND": 404,
    "RESTAURANT_CLOSED": 409,
    "OUT_OF_DELIVERY_AREA": 409,
    "ALLERGEN_CONFLICT": 409,
    "DIET_CONFLICT": 409,
    "CART_RESTAURANT_MISMATCH": 409,
    "DISH_RESTAURANT_MISMATCH": 409,
    "QUANTITY_OUT_OF_RANGE": 422,
    "ADDRESS_REQUIRED": 422,
    "ORDER_NOT_FOUND": 404,
    "CANCEL_NOT_ALLOWED": 409,
    "CONVERSATION_NOT_FOUND": 404,
    "CHAT_BUSY": 409,
    "CHAT_FULL": 409,
}


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        *,
        details: dict[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details or {}
        self.headers = headers


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(_: Request, error: ApiError) -> JSONResponse:
        return error_response(error)

    @app.exception_handler(RuleError)
    async def handle_broken_rule(_: Request, error: RuleError) -> JSONResponse:
        status = RULE_STATUS[error.code]
        return error_response(ApiError(status, error.code, error.message, details=error.details))

    @app.exception_handler(RequestValidationError)
    async def handle_invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
        # FastAPI's default body echoes the input, which here can include a password.
        fields = {
            ".".join(str(part) for part in issue["loc"][1:]) or "body": issue["msg"].removeprefix(
                "Value error, "
            )
            for issue in error.errors()
        }
        message = " ".join(f"{field}: {problem}" for field, problem in fields.items())
        return error_response(ApiError(422, "INVALID_REQUEST", message, details=fields))


def error_response(error: ApiError) -> JSONResponse:
    body = {"code": error.code, "message": error.message, "details": error.details}
    return JSONResponse(body, status_code=error.status, headers=error.headers)
