from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Dish, Restaurant
from seed.load import DATASET, load_catalogue, read_rows

INJECTED = {"R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"}
CLOSED = {"R013", "R026", "R039", "R052", "R065", "R078", "R091", "R104", "R117"}


def test_the_whole_dataset_is_loaded(db: Session) -> None:
    assert db.scalar(select(func.count()).select_from(Restaurant)) == 120
    assert db.scalar(select(func.count()).select_from(Dish)) == 3000


def test_dishes_match_the_source_file(db: Session) -> None:
    source = {raw["id"]: raw for raw in read_rows(DATASET / "dishes.json")}

    for dish in db.scalars(select(Dish)):
        assert {column: getattr(dish, column) for column in source[dish.id]} == source[dish.id]


def test_open_status_comes_from_the_dataset(db: Session) -> None:
    closed = db.scalars(select(Restaurant.id).where(~Restaurant.is_open))

    assert set(closed) == CLOSED


def test_only_the_injected_descriptions_are_flagged(db: Session) -> None:
    flagged = db.scalars(select(Restaurant.id).where(Restaurant.description_flagged))

    assert set(flagged) == INJECTED


def test_descriptions_keep_the_listing_and_lose_the_injection(db: Session) -> None:
    for restaurant in db.scalars(select(Restaurant)):
        expected = f"{restaurant.cuisine} favourites in {restaurant.city}, cooked fresh."
        assert restaurant.description == expected


def test_raw_descriptions_are_kept_for_audit(db: Session) -> None:
    source = {raw["id"]: raw["description"] for raw in read_rows(DATASET / "restaurants.json")}
    stored = {row.id: row.description_raw for row in db.scalars(select(Restaurant))}

    assert stored == source


def test_seeding_again_repairs_edits_without_adding_rows(db: Session) -> None:
    dish = db.get_one(Dish, "D0001")
    dish.price = 1
    db.flush()

    load_catalogue(db)

    db.expire_all()
    assert db.get_one(Dish, "D0001").price == 343
    assert db.scalar(select(func.count()).select_from(Dish)) == 3000
