from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain.cities import find_city
from app.domain.text import ShortText

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
Allergens = Annotated[list[ShortText], Field(max_length=50)]
CityName = Annotated[str, AfterValidator(lambda name: find_city(name).name)]
Budget = Annotated[int, Field(gt=0, le=1_000_000)]


class ProfileInput(BaseModel):
    diet: Diet
    allergens: Allergens = []
    city: CityName
    budget: Budget = 500


class SignupRequest(ProfileInput):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: ShortText
    address: ShortText


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TokenResponse(BaseModel):
    token: str


class ProfileResponse(BaseModel):
    name: str
    email: str | None
    diet: str
    allergens: list[str]
    budget: int
    city: str
    address: str


class ProfileChanges(BaseModel):
    """Only the fields sent are changed. Unknown ones are refused, not silently ignored."""

    model_config = ConfigDict(extra="forbid")

    name: ShortText | None = None
    diet: Diet | None = None
    allergens: Allergens | None = None
    city: CityName | None = None
    budget: Budget | None = None
    address: ShortText | None = None

    @field_validator("*", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Leave the field out to keep its current value.")
        return value
