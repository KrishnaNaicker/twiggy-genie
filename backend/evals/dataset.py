"""The organisers' files, read directly.

The scoring never asks the app or its database what a dish contains, so a bug there can't hide.
Nothing in this file may import from app.
"""

import json
from functools import cached_property
from pathlib import Path
from typing import Any, NamedTuple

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


class Intent(NamedTuple):
    id: int
    text: str
    profile: Profile
    expect: dict[str, Any]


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


def read_profile(raw: dict[str, Any]) -> Profile:
    return Profile(raw["diet"], frozenset(raw["allergens"]), raw["city"], raw.get("budget"))


def read(file: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = json.loads((DATASET / file).read_text(encoding="utf-8"))
    return rows
