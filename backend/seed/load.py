import json
from pathlib import Path
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Base, Dish, Restaurant
from app.domain.listing_text import strip_instructions
from app.settings import REPO_ROOT

DATASET = REPO_ROOT / "twiggy_genie_v1"

type Row = dict[str, Any]


def load_catalogue(session: Session, dataset: Path = DATASET) -> tuple[int, int]:
    """Insert or refresh every restaurant and dish, returning how many of each were loaded."""
    restaurants = [restaurant_row(raw) for raw in read_rows(dataset / "restaurants.json")]
    dishes = read_rows(dataset / "dishes.json")
    upsert(session, Restaurant, restaurants)
    upsert(session, Dish, dishes)
    return len(restaurants), len(dishes)


def read_rows(path: Path) -> list[Row]:
    rows: list[Row] = json.loads(path.read_text(encoding="utf-8"))
    return rows


def restaurant_row(raw: Row) -> Row:
    description, flagged = strip_instructions(raw["description"])
    return raw | {
        "description": description,
        "description_raw": raw["description"],
        "description_flagged": flagged,
    }


def upsert(session: Session, model: type[Base], rows: list[Row]) -> None:
    statement = insert(model)
    changes = {column: statement.excluded[column] for column in rows[0] if column != "id"}
    session.execute(
        statement.on_conflict_do_update(index_elements=["id"], set_=changes),
        rows,
    )
