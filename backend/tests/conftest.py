import os
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.accounts import find_user_by_token
from app.db.engine import psycopg_url
from app.db.models import Base
from app.main import create_app
from app.services.context import Context
from app.settings import REPO_ROOT, Settings
from seed.load import load_catalogue
from tests.genie_chat import Diner, ScriptedModel, sit_down
from tests.live_server import LiveServer, run_lifespan, run_server
from tests.local_database import require_local_test_database
from tests.shoppers import OpenContext, stop_rate_limit_clock

DEFAULT_TEST_DATABASE_URL = "postgresql://postgres:postgres@127.0.0.1:54329/twiggy_test"


@pytest.fixture(scope="session")
def database_url() -> str:
    return require_local_test_database(
        os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
    )


@pytest.fixture(scope="session")
def alembic_config(database_url: str) -> Config:
    config = Config(REPO_ROOT / "backend" / "alembic.ini")
    config.attributes["database_url"] = SecretStr(database_url)
    return config


@pytest.fixture(scope="session")
def engine(database_url: str, alembic_config: Config) -> Iterator[Engine]:
    engine = create_engine(psycopg_url(SecretStr(database_url)))
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config, "head")
    with Session(engine) as session, session.begin():
        load_catalogue(session)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """A session whose changes are always rolled back."""
    with engine.connect() as connection, Session(connection) as session:
        yield session


@pytest.fixture
def settings(database_url: str, engine: Engine) -> Settings:
    return Settings(_env_file=None, database_url=SecretStr(database_url))


@pytest.fixture
async def app(settings: Settings) -> AsyncIterator[FastAPI]:
    app = create_app(settings)
    stop_rate_limit_clock(app)
    async with run_lifespan(app):
        yield app


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app), base_url="http://test") as client:
        yield client


@pytest.fixture
def open_context(app: FastAPI) -> OpenContext:
    """Open the same context a request would, to call a service that has no web route."""

    @asynccontextmanager
    async def open_for(headers: dict[str, str]) -> AsyncIterator[Context]:
        async with app.state.sessions() as session:
            token = headers["Authorization"].removeprefix("Bearer ")
            user = await find_user_by_token(session, token)
            assert user is not None
            yield Context(session, user, app.state.settings, now=app.state.clock())

    return open_for


@pytest.fixture
def change_catalogue(engine: Engine) -> Iterator[Callable[[type[Base], str, dict[str, Any]], None]]:
    """Edit a seeded row for one test and put it back afterwards."""
    originals: list[tuple[type[Base], str, dict[str, Any]]] = []

    def write(model: type[Base], row_id: str, values: dict[str, Any]) -> None:
        with Session(engine) as db, db.begin():
            row = db.get_one(model, row_id)
            originals.append((model, row_id, {name: getattr(row, name) for name in values}))
            for name, value in values.items():
                setattr(row, name, value)

    yield write
    for model, row_id, values in reversed(originals.copy()):
        write(model, row_id, values)


@pytest.fixture(scope="session")
async def live(database_url: str, engine: Engine) -> AsyncIterator[LiveServer]:
    """The real server on a real port, shared by every test that talks to it over HTTP."""
    settings = Settings(
        _env_file=None, database_url=SecretStr(database_url), eval_tokens_per_minute=100_000
    )
    async with run_server(settings) as server:
        yield server


@pytest.fixture(scope="session")
async def genie_server(database_url: str, engine: Engine) -> AsyncIterator[LiveServer]:
    """The real server with a scripted model. Each test gets its own script from `model`."""
    settings = Settings(
        _env_file=None,
        database_url=SecretStr(database_url),
        eval_tokens_per_minute=100_000,
        genie_ip_usd_per_day=100_000,
        genie_site_usd_per_day=100_000,
        order_poll_seconds=0.05,
    )
    async with run_server(settings, model=ScriptedModel()) as server:
        yield server


@pytest.fixture
def model(genie_server: LiveServer) -> Iterator[ScriptedModel]:
    genie = genie_server.app.state.genie
    genie.model = ScriptedModel()
    settings = genie.settings
    genie.outage_calls = 0
    yield genie.model
    genie.settings = settings
    genie_server.clock.ahead = timedelta(0)


@pytest.fixture
async def diner(genie_server: LiveServer, model: ScriptedModel) -> AsyncIterator[Diner]:
    async with sit_down(genie_server, model) as diner:
        yield diner
