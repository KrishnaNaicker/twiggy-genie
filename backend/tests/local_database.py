from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import Session

from app.db.engine import psycopg_url
from app.settings import REPO_ROOT
from seed.load import load_catalogue

SERVER = "postgresql://postgres:postgres@127.0.0.1:54329"

LOCAL_HOSTS = {"localhost", "127.0.0.1"}


def require_local_test_database(database_url: str) -> str:
    """The suite drops and rebuilds its schema, so it must never run against real data."""
    url = make_url(database_url)
    # libpq lets query parameters such as ?host= override the host, so none are allowed.
    is_local = url.host in LOCAL_HOSTS and not url.query
    if not is_local or not (url.database or "").endswith("_test"):
        raise RuntimeError("Tests only run against a local database whose name ends in _test.")
    return database_url


def rebuild_database(name: str) -> str:
    """Make a fresh, seeded database next to the suite's own, for a program that needs one."""
    database_url = require_local_test_database(f"{SERVER}/{name}")
    if not name.isidentifier():
        raise ValueError("The name goes into SQL as it is, so it has to be a plain word.")
    main = create_engine(psycopg_url(SecretStr(f"{SERVER}/postgres")), isolation_level="AUTOCOMMIT")
    with main.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {name}"))
    main.dispose()
    config = Config(REPO_ROOT / "backend" / "alembic.ini")
    config.attributes["database_url"] = SecretStr(database_url)
    command.upgrade(config, "head")
    engine = create_engine(psycopg_url(SecretStr(database_url)))
    with Session(engine) as session, session.begin():
        load_catalogue(session)
    engine.dispose()
    return database_url
