from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints

from app.domain.cities import find_city

# Postgres text columns can't hold NUL characters.
ShortText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]*$"),
]


class ProfileInput(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[ShortText] = Field(default=[], max_length=50)
    city: Annotated[str, AfterValidator(lambda name: find_city(name).name)]
    budget: int = Field(default=500, gt=0, le=1_000_000)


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
