"""Tests for the database connection helper."""
from unittest.mock import MagicMock, patch

from app.db import get_connection


@patch("app.db.psycopg2.connect")
@patch("app.db.get_db_settings")
def test_get_connection_uses_settings(
    mock_settings: MagicMock, mock_connect: MagicMock
) -> None:
    """The connection is opened with the configured settings."""
    mock_settings.return_value = {"host": "h", "dbname": "d"}

    result = get_connection()

    mock_connect.assert_called_once_with(host="h", dbname="d")
    assert result is mock_connect.return_value
