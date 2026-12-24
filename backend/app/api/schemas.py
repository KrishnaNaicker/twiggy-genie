from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain.cities import find_city
from app.domain.hindi import to_latin, unknown_words
from app.domain.text import ShortText
from app.services.views import ProfileView

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
Allergens = Annotated[list[ShortText], Field(max_length=50)]
CityName = Annotated[str, AfterValidator(lambda name: find_city(name).name)]
Budget = Annotated[int, Field(gt=0, le=1_000_000)]


def read_allergen(entry: str) -> str:
    """Refuse a Hindi word we can't read. No dish would ever match it, and nobody would notice."""
    if unread := unknown_words(entry):
        raise ValueError(f"I can't read {', '.join(unread)}. Please write it in English.")
    return to_latin(entry)


# What people type into the website's form. /api/eval/token takes its words as they are.
TypedAllergens = Annotated[
    list[Annotated[ShortText, AfterValidator(read_allergen)]], Field(max_length=50)
]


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
    allergens: TypedAllergens = []


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TokenResponse(BaseModel):
    token: str


class ProfileResponse(ProfileView):
    name: str
    email: str | None


class ProfileChanges(BaseModel):
    """Only the fields sent are changed. Unknown ones are refused, not silently ignored."""

    model_config = ConfigDict(extra="forbid")

    name: ShortText | None = None
    diet: Diet | None = None
    allergens: TypedAllergens | None = None
    city: CityName | None = None
    budget: Budget | None = None
    address: ShortText | None = None

    @field_validator("*", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Leave the field out to keep its current value.")
        return value
