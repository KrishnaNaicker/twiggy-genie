from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.agent.genie import build_genie
from app.agent.model import Model
from app.api import auth, cart, eval_token, genie, health, orders, restaurants
from app.api.errors import install_error_handlers
from app.api.rate_limit import RateLimiter, RateLimits
from app.db.engine import build_engine
from app.mcp.http import build_http_app, build_server
from app.services.context import Clock, system_clock
from app.settings import Settings


def create_app(
    settings: Settings | None = None, clock: Clock = system_clock, model: Model | None = None
) -> FastAPI:
    settings = settings or Settings()
    engine = build_engine(settings.database_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    mcp_server = build_server(sessions, settings, clock)
    mcp_app = build_http_app(mcp_server, settings.public_hosts)

    chat_genie = build_genie(settings, sessions, clock, model)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with mcp_server.session_manager.run():
            yield
            if chat_genie is not None:
                await chat_genie.close()
        await engine.dispose()

    app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)
    app.state.settings = settings
    app.state.clock = clock
    app.state.sessions = sessions
    app.state.genie = chat_genie
    app.state.rate_limits = RateLimits(
        eval_tokens=RateLimiter(settings.eval_tokens_per_minute),
        signups=RateLimiter(settings.signups_per_minute),
        logins=RateLimiter(settings.logins_per_minute),
        logins_per_email=RateLimiter(settings.logins_per_email_per_minute),
    )
    install_error_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_web_origins,
        allow_methods=["GET", "POST", "PATCH", "PUT"],
        allow_headers=["Authorization", "Content-Type"],
        # Date lets the website count a ticket's time down without trusting the user's clock.
        expose_headers=["Date", "Retry-After"],
        max_age=7200,
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(eval_token.router)
    app.include_router(restaurants.router)
    app.include_router(cart.router)
    app.include_router(orders.router)
    app.include_router(genie.router)
    # This matches every path, so it has to come after the routes above.
    app.mount("/", mcp_app)
    return app
