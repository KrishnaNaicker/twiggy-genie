import pytest
from httpx import AsyncClient
from pydantic import SecretStr, ValidationError

from app.settings import Settings
from tests.local_database import require_local_test_database


async def test_health_reaches_the_database(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_settings_never_print_the_database_url() -> None:
    settings = Settings(_env_file=None, database_url=SecretStr("postgresql://u:hunter2@db/x"))

    assert "hunter2" not in repr(settings)
    assert "hunter2" not in str(settings.model_dump())


def test_invalid_settings_do_not_echo_the_value() -> None:
    with pytest.raises(ValidationError) as error:
        Settings.model_validate({"database_url": ["hunter2"]})

    assert "hunter2" not in str(error.value)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://u:p@aws-0-ap-south-1.pooler.supabase.com:5432/postgres",
        "postgresql://u:p@aws-0-ap-south-1.pooler.supabase.com:5432/twiggy_test",
        "postgresql://u:p@localhost:5432/postgres",
        "postgresql://u:p@localhost:5432/twiggy_test?host=db.supabase.co",
    ],
)
def test_suite_refuses_anything_but_a_local_test_database(url: str) -> None:
    with pytest.raises(RuntimeError):
        require_local_test_database(url)
