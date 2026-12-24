"""Trying a cut-off message again without doing its finished work twice.

The model sees what was done, but may still repeat it. So the cart is compared with how it was
before the first try, and any part of a change that is already in there is not made again.
"""

import re
from typing import Any

from pydantic import BaseModel

from app.domain.chat_limits import numbers_in
from app.domain.hindi import to_latin

NUMBER_WORDS = {
    **{"one": 1, "two": 2, "three": 3, "four": 4, "five": 5},
    **{"six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10},
    **{"ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5},
}
SIZE = re.compile(r"\s*\([^)]*\)\s*$")


class Portion(BaseModel):
    dish_id: str
    name: str
    quantity: int


class Attempt(BaseModel):
    """A message Genie hasn't finished answering, and the cart from before it."""

    message: str
    before: list[Portion]


def portions(cart: dict[str, Any]) -> list[Portion]:
    return [Portion.model_validate(line) for line in cart["lines"]]


class Redo:
    def __init__(self, attempt: Attempt, cart: dict[str, Any]) -> None:
        before, now = attempt.before, portions(cart)
        self.said = numbers_said(attempt.message)
        self.names = {portion.dish_id: portion.name for portion in [*before, *now]}
        changes = dict.fromkeys(self.names, 0)
        for portion in now:
            changes[portion.dish_id] += portion.quantity
        for portion in before:
            changes[portion.dish_id] -= portion.quantity
        self.changes = {dish_id: change for dish_id, change in changes.items() if change}

    @property
    def note(self) -> str | None:
        """Tell the model what is done, so that it only does the rest."""
        if not self.changes:
            return None
        done = ", ".join(
            f"{'added' if change > 0 else 'removed'} {abs(change)} {self.names[dish_id]}"
            for dish_id, change in self.changes.items()
        )
        return (
            f"This message was cut off before you finished. That try already {done}. Don't do it"
            " again. Do only what is left, then preview the order."
        )

    def left_to_add(self, dish_id: str, quantity: int) -> int:
        """Say how many are still missing. What was already added only counts once."""
        covered = min(quantity, max(self.changes.get(dish_id, 0), 0))
        if covered:
            self.changes[dish_id] -= covered
        return quantity - covered

    def take_similar(self, name: str) -> str | None:
        """Find an added dish that differs only in its size, such as "Pani Puri (Combo)"."""
        for dish_id, change in self.changes.items():
            if change > 0 and SIZE.sub("", self.names[dish_id]) == SIZE.sub("", name):
                self.changes[dish_id] = 0
                return self.names[dish_id]
        return None

    def already_set(self, dish_id: str, *, current: int, wanted: int) -> bool:
        """Say whether going from current to wanted would repeat a change that was made.

        "Add one more" makes the model count up from the cart it sees, which has the extra one in
        it. "Make it three" names the number itself, so setting it is always safe.
        """
        change, step = self.changes.get(dish_id, 0), wanted - current
        if step > 0:
            return wanted not in self.said and step <= change
        if step < 0:
            return step >= change
        return wanted == 0 and change < 0


def numbers_said(message: str) -> set[int]:
    words = re.findall(r"[a-z]+", to_latin(message).lower())
    return numbers_in(message) | {NUMBER_WORDS[word] for word in words if word in NUMBER_WORDS}
