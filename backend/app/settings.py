from pathlib import Path

from pydantic import SecretStr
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
    # One or more names, separated by commas. Render sets the second variable by itself.
    public_host: str = ""
    render_external_hostname: str = ""

    @property
    def public_hosts(self) -> list[str]:
        names = f"{self.public_host},{self.render_external_hostname}".split(",")
        bare = [name.strip().removeprefix("https://").rstrip("/") for name in names]
        return list(dict.fromkeys(name for name in bare if name))
