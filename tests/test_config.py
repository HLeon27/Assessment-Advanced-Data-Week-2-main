"""Tests for database settings loading."""
import pytest

from app.config import get_db_settings

DB_VARS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove DB variables so tests do not depend on the developer's .env."""
    monkeypatch.setattr("app.config.load_dotenv", lambda: None)
    for name in DB_VARS:
        monkeypatch.delenv(name, raising=False)


def test_reads_settings_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """All settings come from environment variables."""
    monkeypatch.setenv("DB_HOST", "db.example")
    monkeypatch.setenv("DB_PORT", "6543")
    monkeypatch.setenv("DB_NAME", "pangolin")
    monkeypatch.setenv("DB_USER", "tester")
    monkeypatch.setenv("DB_PASSWORD", "secret")

    assert get_db_settings() == {
        "host": "db.example",
        "port": 6543,
        "dbname": "pangolin",
        "user": "tester",
        "password": "secret",
    }


def test_optional_values_have_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Host, port and password are optional."""
    monkeypatch.setenv("DB_NAME", "pangolin")
    monkeypatch.setenv("DB_USER", "tester")

    settings = get_db_settings()

    assert settings["host"] == "localhost"
    assert settings["port"] == 5432
    assert settings["password"] is None


@pytest.mark.parametrize("missing", ["DB_NAME", "DB_USER"])
def test_missing_required_setting_raises(
    monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    """A clear error names the missing variable."""
    monkeypatch.setenv("DB_NAME", "pangolin")
    monkeypatch.setenv("DB_USER", "tester")
    monkeypatch.delenv(missing)

    with pytest.raises(RuntimeError, match=missing):
        get_db_settings()
