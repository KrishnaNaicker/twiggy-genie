from alembic import context
from sqlalchemy import create_engine

from app.db.engine import psycopg_url
from app.db.models import Base
from app.settings import Settings


def run_migrations() -> None:
    # Tests pass their own database through config.attributes and never load the real settings.
    database_url = context.config.attributes.get("database_url") or Settings().database_url
    engine = create_engine(psycopg_url(database_url))
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
