from pydantic import SecretStr
from sqlalchemy import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


def psycopg_url(database_url: SecretStr) -> URL:
    """Accept the plain postgresql:// string that Supabase hands out."""
    return make_url(database_url.get_secret_value()).set(drivername="postgresql+psycopg")


def build_engine(database_url: SecretStr) -> AsyncEngine:
    # Query parameters hold emails and password hashes, so they stay out of error logs.
    # Supabase's free session pooler allows 15 connections in total, so stay well below that.
    return create_async_engine(
        psycopg_url(database_url),
        pool_size=5,
        max_overflow=5,
        pool_pre_ping=True,
        hide_parameters=True,
    )
