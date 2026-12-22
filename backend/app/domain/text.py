from typing import Annotated

from pydantic import BeforeValidator, Field, StringConstraints

# Postgres text columns can't hold NUL characters.
ShortText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]*$"),
]


def blank_to_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


# Entries are matched against dish data, so blanks and words like "none" are dropped, not refused.
AllergyWords = Annotated[
    list[Annotated[str, StringConstraints(max_length=200, pattern=r"^[^\x00]*$")]],
    Field(max_length=50),
]


def one_as_list(value: object) -> object:
    """Read a single word, such as "peanuts", as a list of one."""
    return [value] if isinstance(value, str) else value


# Assistants often send "" for a filter they don't mean to use.
OptionalText = Annotated[ShortText | None, BeforeValidator(blank_to_none)]
