"""Tests for the sales repository (all database access is mocked)."""
from datetime import date
from unittest.mock import MagicMock

import pytest

from app.repository import record_sale

COUNTY = {"name": "Surrey", "la_code": "E10000030", "region": "South East"}


def cursor_of(connection: MagicMock) -> MagicMock:
    """Return the mocked cursor used inside the context manager."""
    return connection.cursor.return_value.__enter__.return_value


@pytest.mark.parametrize("county_is_new", [True, False])
def test_record_sale_returns_sale_id_and_commits(
    mock_connection: MagicMock, county_is_new: bool
) -> None:
    """The sale id is returned and the transaction committed."""
    cursor_of(mock_connection).fetchone.side_effect = [
        (7,),  # product id
        (3, county_is_new),  # county id, inserted flag
        (42,),  # sale id
    ]

    sale_id = record_sale(
        mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY
    )

    assert sale_id == 42
    mock_connection.commit.assert_called_once()


def test_links_warehouses_only_for_new_counties(mock_connection: MagicMock) -> None:
    """county_warehouse is populated from region_warehouse on first insert only."""
    cursor_of(mock_connection).fetchone.side_effect = [(7,), (3, True), (42,)]
    record_sale(mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY)
    new_sql = [c.args[0] for c in cursor_of(mock_connection).execute.call_args_list]

    cursor_of(mock_connection).reset_mock()
    cursor_of(mock_connection).fetchone.side_effect = [(7,), (3, False), (43,)]
    record_sale(mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY)
    existing_sql = [
        c.args[0] for c in cursor_of(mock_connection).execute.call_args_list
    ]

    assert any("county_warehouse" in sql for sql in new_sql)
    assert not any("county_warehouse" in sql for sql in existing_sql)


def test_values_are_passed_as_parameters(mock_connection: MagicMock) -> None:
    """User-supplied values are never interpolated into the SQL text."""
    cursor_of(mock_connection).fetchone.side_effect = [(7,), (3, True), (42,)]

    record_sale(mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY)

    for call in cursor_of(mock_connection).execute.call_args_list:
        assert "C42816593000" not in call.args[0]
        assert "Surrey" not in call.args[0]


def test_rolls_back_on_error(mock_connection: MagicMock) -> None:
    """A failure mid-way leaves nothing half-written."""
    cursor_of(mock_connection).execute.side_effect = RuntimeError("boom")

    with pytest.raises(RuntimeError):
        record_sale(mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY)

    mock_connection.rollback.assert_called_once()
    mock_connection.commit.assert_not_called()
