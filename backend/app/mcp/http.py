from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import AnyHttpUrl
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.applications import Starlette
from starlette.routing import Route

from app.accounts import find_user_by_token
from app.mcp.server import TwiggyServer
from app.mcp.tools import INSTRUCTIONS, Tools
from app.services.context import Clock
from app.settings import Settings

LOCAL_HOSTS = ["localhost", "127.0.0.1", "[::1]"]


class TwiggyTokens:
    """Accept the bearer tokens that login and the eval endpoint hand out."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions

    async def verify_token(self, token: str) -> AccessToken | None:
        async with self.sessions() as session:
            user = await find_user_by_token(session, token)
        return AccessToken(token=token, client_id=str(user.id), scopes=[]) if user else None


def build_server(
    sessions: async_sessionmaker[AsyncSession], settings: Settings, clock: Clock
) -> TwiggyServer:
    server = TwiggyServer(
        "Twiggy",
        instructions=INSTRUCTIONS,
        token_verifier=TwiggyTokens(sessions),
        # Leaving out resource_server_url stops the SDK advertising an OAuth sign-in we don't have.
        # It insists on an issuer all the same, which then goes unused.
        auth=AuthSettings(issuer_url=AnyHttpUrl("http://localhost"), resource_server_url=None),
    )
    Tools(sessions, settings, clock).register(server)
    return server


def build_http_app(server: TwiggyServer, public_hosts: list[str]) -> Starlette:
    app = server.streamable_http_app(
        # Without sessions, a restart or a move to the backup host doesn't cut anyone off.
        stateless_http=True,
        json_response=True,
        transport_security=allow_hosts(public_hosts),
    )
    # Starlette would redirect /mcp/ to an http:// address, which MCP clients refuse to follow.
    [endpoint] = [route for route in app.routes if isinstance(route, Route)]
    app.router.routes.append(Route("/mcp/", endpoint=endpoint.endpoint))
    return app


def allow_hosts(public_hosts: list[str]) -> TransportSecuritySettings:
    hosts = LOCAL_HOSTS + public_hosts
    return TransportSecuritySettings(
        allowed_hosts=hosts + [f"{host}:*" for host in hosts],
        allowed_origins=[f"http://{host}:*" for host in LOCAL_HOSTS]
        + [f"https://{host}" for host in public_hosts],
    )
