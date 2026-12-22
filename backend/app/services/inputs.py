"""What callers may send, with the limits and wording that assistants see in the tool schemas.

Ids and quantities accept any value here, so that our own checks can answer with our own codes.
"""

from typing import Annotated, Any

from pydantic import BeforeValidator, Field, WithJsonSchema

from app.domain.guardrails import MAX_QUANTITY
from app.domain.text import AllergyWords, OptionalText, blank_to_none, one_as_list

Query = Annotated[
    OptionalText,
    Field(description="Only the name of a dish, cuisine or restaurant, such as masala dosa."),
]
Cuisine = Annotated[OptionalText, Field(description="Such as North Indian, Chinese or Desserts.")]
VegOnly = Annotated[bool, Field(description="true shows only vegetarian dishes, without egg.")]
MaxPrice = Annotated[int | None, Field(ge=1, description="Highest price of one dish, in rupees.")]
MinRating = Annotated[float | None, Field(ge=0, le=5, description="Lowest restaurant rating.")]
MaxEtaMinutes = Annotated[int | None, Field(ge=1, description="Longest delivery time.")]
MinSpice = Annotated[
    int | None, Field(ge=0, le=5, description="Use 3 for spicy food and 4 for very spicy.")
]
MaxSpice = Annotated[
    int | None, Field(ge=0, le=5, description="Use 2 for mild food and 0 for no spice.")
]
Avoid = Annotated[
    AllergyWords,
    BeforeValidator(one_as_list),
    Field(
        description="Allergies or foods to leave out that the user said in chat, such as peanuts."
        " This adds to the profile and never replaces it."
    ),
]
IncludeClosed = Annotated[bool, Field(description="true also lists restaurants that are closed.")]
Limit = Annotated[int, Field(ge=1, le=25, description="Most restaurants to return.")]
MaxTotal = Annotated[
    int | None, Field(ge=1, description="The user's limit for the whole order, in rupees.")
]
ReplaceCart = Annotated[
    bool,
    Field(
        description="true empties a cart from another restaurant first. Ask the user before this."
    ),
]
Acknowledge = Annotated[
    list[str],
    BeforeValidator(one_as_list),
    Field(description="Values from requires_ack that the user has agreed to, such as HIGH_VALUE."),
]


def any_value(schema: dict[str, Any], description: str) -> Any:
    return WithJsonSchema(schema | {"description": description})


def id_schema(pattern: str) -> dict[str, Any]:
    return {"type": "string", "pattern": pattern}


def or_null(schema: dict[str, Any]) -> dict[str, Any]:
    return {"anyOf": [schema, {"type": "null"}]}


RESTAURANT = id_schema(r"^R\d{3}$")
DISH = id_schema(r"^D\d{4}$")
ORDER = id_schema("^ORD-")

RestaurantId = Annotated[object, any_value(RESTAURANT, "Such as R001.")]
OptionalRestaurantId = Annotated[
    object,
    BeforeValidator(blank_to_none),
    any_value(or_null(RESTAURANT), "The restaurant this dish should be from, as a check."),
]
DishId = Annotated[object, any_value(DISH, "Such as D0001, from a search or menu.")]
OrderId = Annotated[object, any_value(ORDER, "The order_id from place_order.")]
OptionalOrderId = Annotated[
    object,
    BeforeValidator(blank_to_none),
    any_value(or_null(ORDER), "Leave out for the latest order."),
]
ConfirmationId = Annotated[
    object, any_value(id_schema("^cnf_"), "The confirmation_id from the latest preview_order.")
]
QuantityToAdd = Annotated[
    object, any_value({"type": "integer", "minimum": 1, "maximum": MAX_QUANTITY}, "How many.")
]
QuantityToSet = Annotated[
    object,
    any_value({"type": "integer", "minimum": 0, "maximum": MAX_QUANTITY}, "0 removes the dish."),
]
