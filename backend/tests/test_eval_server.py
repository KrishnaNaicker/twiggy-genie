import pytest

from evals.server import local_settings

LOCAL = "postgresql://postgres:postgres@127.0.0.1:54329/evals_test"
LIVE = "postgresql://u:p@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres"


def test_a_run_stays_on_this_machine_whatever_the_environment_says(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", LIVE)
    monkeypatch.setenv("GENIE_MCP_URL", "https://twiggy.example.com/mcp")
    monkeypatch.setenv("GENIE_MODEL", "claude-haiku-5-5")
    monkeypatch.setenv("GENIE_SITE_USD_PER_DAY", "500")

    settings = local_settings(LOCAL, model="sonnet", max_usd=0.25)

    assert settings.database_url.get_secret_value() == LOCAL
    assert settings.mcp_url.startswith("http://127.0.0.1:")
    assert settings.genie_model == "claude-sonnet-5-6"
    assert settings.genie_site_usd_per_day == settings.genie_ip_usd_per_day == 0.25


def test_a_run_refuses_a_database_that_is_not_local() -> None:
    with pytest.raises(RuntimeError):
        local_settings(LIVE, model="sonnet", max_usd=1)
