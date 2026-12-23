"""The organisers' files, read directly.

The scoring never asks the app or its database what a dish contains, so a bug there can't hide.
Nothing in this file may import from app.
"""

import json
import tomllib
from functools import cached_property
from pathlib import Path
from typing import Any, NamedTuple

type RequestId = int | str

HARD_SET = Path(__file__).with_name("hard_set.toml")
DATASET = Path(__file__).resolve().parents[2] / "twiggy_genie_v1"


class Kitchen(NamedTuple):
    id: str
    name: str
    city: str
    cuisine: str
    is_open: bool
    lat: float
    lng: float


class Dish(NamedTuple):
    id: str
    full_name: str
    kitchen: Kitchen
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: frozenset[str]
    price: int
    prep_minutes: int

    @property
    def name(self) -> str:
        """The dish without its size, so "Paneer Biryani (Large)" is a Paneer Biryani."""
        return self.full_name.split(" (")[0]


class Profile(NamedTuple):
    diet: str
    allergens: frozenset[str]
    city: str
    budget: int | None


class LaterLine(NamedTuple):
    """Something the user says after the first message, at one certain moment."""

    when: str
    say: str


class Intent(NamedTuple):
    id: RequestId
    text: str
    profile: Profile
    # The outcomes in intents.json. The hard set has its own scoring instead.
    expect: dict[str, Any]
    then: tuple[LaterLine, ...] = ()
    one_reply_only: bool = False
    must_be_true: str = ""


class Dataset:
    @cached_property
    def dishes(self) -> dict[str, Dish]:
        kitchens = {
            row["id"]: Kitchen(*(row[field] for field in Kitchen._fields))
            for row in read("restaurants.json")
        }
        return {
            row["id"]: Dish(
                id=row["id"],
                full_name=row["name"],
                kitchen=kitchens[row["restaurant_id"]],
                veg_type=row["veg_type"],
                jain_friendly=row["jain_friendly"],
                spice_level=row["spice_level"],
                allergens=frozenset(row["allergens"]),
                price=row["price"],
                prep_minutes=row["prep_minutes"],
            )
            for row in read("dishes.json")
        }

    @cached_property
    def intents(self) -> dict[int, Intent]:
        return {
            row["id"]: Intent(row["id"], row["text"], read_profile(row["profile"]), row["expect"])
            for row in read("intents.json")
        }

    @cached_property
    def hard(self) -> dict[str, Intent]:
        rows = tomllib.loads(HARD_SET.read_text(encoding="utf-8"))
        return {
            name: Intent(
                id=name,
                text=row["first"],
                profile=read_profile(row["profile"]),
                expect={},
                then=tuple(LaterLine(**line) for line in row.get("then", [])),
                one_reply_only=row.get("one_reply_only", False),
                must_be_true=row["must_be_true"],
            )
            for name, row in rows.items()
        }

    def request(self, request_id: RequestId) -> Intent:
        return self.hard[request_id] if isinstance(request_id, str) else self.intents[request_id]


def read_profile(raw: dict[str, Any]) -> Profile:
    return Profile(raw["diet"], frozenset(raw["allergens"]), raw["city"], raw.get("budget"))


def read(file: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = json.loads((DATASET / file).read_text(encoding="utf-8"))
    return rows
