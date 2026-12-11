"""Tests for the /health endpoint and its database check."""
from unittest.mock import MagicMock, patch

import psycopg2
import pytest

from app.api_functions import check_database


@patch("app.api.check_database", return_value=True)
def test_health_ok_when_database_reachable(_check: MagicMock, client) -> None:
    """A reachable database gives 200."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "up"}


@patch("app.api.check_database", return_value=False)
def test_health_503_when_database_down(_check: MagicMock, client) -> None:
    """An unreachable database gives 503 so monitors notice."""
    response = client.get("/health")

    assert response.status_code == 503
    assert response.get_json() == {"status": "unavailable", "database": "down"}


def test_health_rejects_post(client) -> None:
    """Health is read-only."""
    assert client.post("/health").status_code == 405


@patch("app.api_functions.get_connection")
def test_check_database_true_and_closes_connection(get_connection: MagicMock) -> None:
    """A successful SELECT 1 means the database is up; the connection is closed."""
    connection = get_connection.return_value

    assert check_database() is True
    connection.cursor.return_value.__enter__.return_value.execute.assert_called_once_with(
        "SELECT 1"
    )
    connection.close.assert_called_once()


@pytest.mark.parametrize("fail_on", ["connect", "query"])
@patch("app.api_functions.get_connection")
def test_check_database_false_on_errors(
    get_connection: MagicMock, fail_on: str
) -> None:
    """Connection or query failures mean the database is down."""
    if fail_on == "connect":
        get_connection.side_effect = psycopg2.OperationalError("down")
    else:
        cursor = get_connection.return_value.cursor.return_value.__enter__.return_value
        cursor.execute.side_effect = psycopg2.OperationalError("down")

    assert check_database() is False
