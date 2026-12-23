import re
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Validation errors would otherwise print the offending value, which may be a secret.
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: SecretStr
    login_token_days: int = 7
    eval_token_days: int = 45
    eval_tokens_per_minute: int = 60
    signups_per_minute: int = 10
    logins_per_minute: int = 20
    logins_per_email_per_minute: int = 5
    client_ip_header: str | None = None
    confirmation_ttl_seconds: int = 300
    same_city_delivery_only: bool = True
    road_factor: float = 1.4
    delivery_speed_kmh: float = 25
    simulator_speed: float = 15
    port: int = 8000
    anthropic_api_key: SecretStr | None = None
    genie_model: Literal["claude-sonnet-5-6", "claude-haiku-5-5"] = "claude-sonnet-5-6"
    genie_effort: Literal["low", "medium", "high"] = "medium"
    genie_max_tokens: int = 4096
    genie_model_timeout_seconds: float = 60
    genie_tool_calls_per_reply: int = 12
    genie_message_characters: int = 1000
    genie_messages_per_chat: int = 40
    # Longer than one model call can take, since every step of a reply renews it.
    genie_busy_seconds: int = 120
    genie_user_usd_per_day: float = 0.5
    genie_ip_usd_per_day: float = 1
    genie_site_usd_per_day: float = 3
    # Genie's own way to /mcp. By default that is this server, over the loopback address.
    genie_mcp_url: str = ""
    stream_keep_alive_seconds: float = 15
    order_poll_seconds: float = 2
    # The website's exact addresses, such as https://genie.example.com, separated by commas.
    web_origins: str = ""
    # One or more names, separated by commas. Render sets the second variable by itself.
    public_host: str = ""
    render_external_hostname: str = ""

    @field_validator("web_origins")
    @classmethod
    def refuse_wildcards(cls, value: str) -> str:
        """Only our own website may read answers in a browser, so a * is always a mistake."""
        for origin in split_names(value):
            if not re.fullmatch(r"https?://[A-Za-z0-9.:-]+", origin):
                raise ValueError("Give exact addresses, such as https://genie.example.com.")
        return value

    @property
    def allowed_web_origins(self) -> list[str]:
        return split_names(self.web_origins)

    @property
    def mcp_url(self) -> str:
        return self.genie_mcp_url or f"http://127.0.0.1:{self.port}/mcp"

    @property
    def public_hosts(self) -> list[str]:
        names = split_names(f"{self.public_host},{self.render_external_hostname}")
        return list(dict.fromkeys(name.removeprefix("https://") for name in names))


def split_names(names: str) -> list[str]:
    return [tidy for name in names.split(",") if (tidy := name.strip().rstrip("/"))]
