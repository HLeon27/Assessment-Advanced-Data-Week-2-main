"""Shared pytest fixtures."""
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def mock_connection() -> MagicMock:
    """Return a mocked psycopg2 connection whose cursor works as a context manager."""
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value = MagicMock()
    return connection
