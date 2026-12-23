"""The real server on this machine, with its own database and every Claude call written down.

Nothing here can reach Supabase or Render: .env only supplies the API key.
"""

import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass, field
from typing import Any
from urllib.parse import urlsplit

import anthropic
from pydantic import SecretStr

from app.agent.model import Model, ModelUnavailable, Reply, Usage
from app.settings import Settings
from evals.evidence import ModelCall, Tokens
from tests.live_server import LiveServer, run_server
from tests.local_database import LOCAL_HOSTS, rebuild_database, require_local_test_database

DATABASE_NAME = "evals_test"
MODELS = {"sonnet": "claude-sonnet-5-6", "haiku": "claude-haiku-5-5"}
EFFORT = "medium"
NO_CREDIT = "credit balance is too low"


@dataclass
class Recorder:
    """Stands between Genie and Claude, and only takes notes."""

    model: Model
    calls: list[ModelCall] = field(default_factory=list)
    # Claude turned us away over the bill, which says nothing about Genie.
    out_of_credit: bool = False

    async def reply(
        self,
        *,
        system: str,
        tools: list[dict[str, Any]],
        messages: list[dict[str, Any]],
        may_use_tools: bool,
        on_input: Callable[[Usage], None],
        on_text: Callable[[str], None],
    ) -> Reply:
        started = time.monotonic()
        call = ModelCall(seconds=0, tokens=None)
        self.calls.append(call)
        try:
            reply = await self.model.reply(
                system=system,
                tools=tools,
                messages=messages,
                may_use_tools=may_use_tools,
                on_input=on_input,
                on_text=on_text,
            )
            call.tokens = Tokens(**asdict(reply.usage))
            return reply
        except ModelUnavailable as error:
            self.out_of_credit = self.out_of_credit or is_about_credit(error)
            raise
        finally:
            call.seconds = time.monotonic() - started


def is_about_credit(error: ModelUnavailable) -> bool:
    """Tell an unpaid bill from any other refusal. A request that Genie built badly is also a 400,
    and that one has to count as a failure.
    """
    cause = error.__cause__
    return isinstance(cause, anthropic.APIStatusError) and NO_CREDIT in str(cause.body)


def local_settings(database_url: str, *, model: str, max_usd: float) -> Settings:
    """Settings for one run. Whatever .env or the shell says about addresses is overruled."""
    settings = Settings(
        database_url=SecretStr(require_local_test_database(database_url)),
        # Genie would order at Render if .env sent it to the live /mcp.
        genie_mcp_url="",
        client_ip_header=None,
        web_origins="",
        public_host="",
        render_external_hostname="",
        genie_model=MODELS[model],
        genie_effort=EFFORT,
        # The database starts empty, so the site's daily limit is exactly this run's limit. It is
        # checked before every model call.
        genie_site_usd_per_day=max_usd,
        genie_ip_usd_per_day=max_usd,
        eval_tokens_per_minute=100_000,
    )
    if urlsplit(settings.mcp_url).hostname not in LOCAL_HOSTS:
        raise RuntimeError("Genie has to use the local shop.")
    return settings


class EvalServer:
    def __init__(self, live: LiveServer) -> None:
        self.url = live.url
        self.app = live.app
        self.genie = live.app.state.genie
        self.recorder = Recorder(self.genie.model)
        self.genie.model = self.recorder

    @property
    def most_a_call_costs(self) -> float:
        cost: float = self.genie.most_a_call_costs
        return cost


@asynccontextmanager
async def open_server(
    *, model: str, max_usd: float, stand_in: Model | None = None
) -> AsyncIterator[EvalServer]:
    """Start with an empty database. stand_in replaces Claude in the tests."""
    settings = local_settings(rebuild_database(DATABASE_NAME), model=model, max_usd=max_usd)
    if settings.anthropic_api_key is None and stand_in is None:
        raise SystemExit("ANTHROPIC_API_KEY is missing from .env, so Genie can't talk.")
    async with run_server(settings, model=stand_in) as live:
        yield EvalServer(live)
