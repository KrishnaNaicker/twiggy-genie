from typing import Annotated

from pydantic import BeforeValidator, StringConstraints

# Postgres text columns can't hold NUL characters.
ShortText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]*$"),
]


def blank_to_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


# Assistants often send "" for a filter they don't mean to use.
OptionalText = Annotated[ShortText | None, BeforeValidator(blank_to_none)]
