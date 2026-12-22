import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import User


def test_migration_matches_the_models(engine: Engine, alembic_config: Config) -> None:
    command.check(alembic_config)


def test_every_table_has_row_level_security_and_no_policies(db: Session) -> None:
    unprotected = db.scalars(
        text(
            "SELECT relname FROM pg_class WHERE relkind = 'r' AND NOT relrowsecurity"
            " AND relnamespace = 'public'::regnamespace"
        )
    ).all()
    policies = db.scalars(text("SELECT policyname FROM pg_policies")).all()

    assert unprotected == []
    assert policies == []


def test_other_roles_see_no_rows_even_with_select_granted(db: Session) -> None:
    db.add(make_user())
    db.flush()
    db.execute(text("CREATE ROLE data_api_visitor"))
    db.execute(text("GRANT USAGE ON SCHEMA public TO data_api_visitor"))
    db.execute(text("GRANT SELECT ON users TO data_api_visitor"))

    owner_count = db.scalar(text("SELECT count(*) FROM users"))
    db.execute(text("SET LOCAL ROLE data_api_visitor"))
    visitor_count = db.scalar(text("SELECT count(*) FROM users"))

    assert owner_count
    assert visitor_count == 0


@pytest.mark.parametrize(
    "bad_value", [{"diet": "vegan"}, {"allergens": ["fish"]}, {"budget": 0}, {"budget": -5}]
)
def test_users_reject_invalid_profiles(db: Session, bad_value: dict[str, object]) -> None:
    db.add(make_user(**bad_value))

    with pytest.raises(IntegrityError):
        db.flush()


def test_emails_are_unique_regardless_of_case(db: Session) -> None:
    db.add_all([make_user(email="asha@example.com"), make_user(email="Asha@Example.com")])

    with pytest.raises(IntegrityError):
        db.flush()


def make_user(**overrides: object) -> User:
    profile: dict[str, object] = {
        "name": "Asha",
        "diet": "veg",
        "city": "Pune",
        "address_line": "Pune centre",
        "lat": 18.5116,
        "lng": 73.8745,
    }
    return User(**(profile | overrides))
