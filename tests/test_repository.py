"""Tests for the sales repository (all database access is mocked)."""
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.repository import (
    fetch_totals,
    fetch_units_by_warehouse_county,
    fetch_warehouses,
    record_sale,
)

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


def test_unmapped_region_is_recorded_with_warning(
    mock_connection: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    """A new county with no warehouse mapping is still saved, but flagged."""
    cursor = cursor_of(mock_connection)
    cursor.fetchone.side_effect = [(7,), (3, True), (42,)]
    cursor.rowcount = 0

    with caplog.at_level("WARNING"):
        sale_id = record_sale(
            mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY
        )

    assert sale_id == 42
    mock_connection.commit.assert_called_once()
    assert "E10000030" in caplog.text
    assert "South East" in caplog.text


def test_mapped_region_does_not_warn(
    mock_connection: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    """No warning when the new county was linked to a warehouse."""
    cursor = cursor_of(mock_connection)
    cursor.fetchone.side_effect = [(7,), (3, True), (42,)]
    cursor.rowcount = 1

    with caplog.at_level("WARNING"):
        record_sale(mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY)

    assert caplog.text == ""


def test_rolls_back_on_error(mock_connection: MagicMock) -> None:
    """A failure mid-way leaves nothing half-written."""
    cursor_of(mock_connection).execute.side_effect = RuntimeError("boom")

    with pytest.raises(RuntimeError):
        record_sale(mock_connection, date(2026, 5, 1), "C42816593000", 2, COUNTY)

    mock_connection.rollback.assert_called_once()
    mock_connection.commit.assert_not_called()


def test_fetch_warehouses_returns_names_in_order(mock_connection: MagicMock) -> None:
    """Warehouse regions come back as a plain list."""
    cursor_of(mock_connection).fetchall.return_value = [("north_east",), ("london",)]

    assert fetch_warehouses(mock_connection) == ["north_east", "london"]


def test_fetch_totals_uses_half_open_date_range(mock_connection: MagicMock) -> None:
    """Totals are read for [start, end) using query parameters."""
    cursor = cursor_of(mock_connection)
    cursor.fetchone.return_value = (396, 205)

    totals = fetch_totals(mock_connection, date(2026, 4, 1), date(2026, 7, 1))

    assert totals == {"units": 396, "orders": 205}
    sql, params = cursor.execute.call_args.args
    assert params == (date(2026, 4, 1), date(2026, 7, 1))
    assert "sale_date >= %s" in sql
    assert "sale_date < %s" in sql


def test_fetch_units_splits_across_warehouses(mock_connection: MagicMock) -> None:
    """Rows become dicts; units are floats and unassigned has no warehouse."""
    cursor = cursor_of(mock_connection)
    cursor.fetchall.return_value = [
        ("south_east", "Surrey", Decimal("4.50")),
        (None, "Cardiff", Decimal("2")),
    ]

    rows = fetch_units_by_warehouse_county(
        mock_connection, date(2026, 5, 1), date(2026, 6, 1)
    )

    assert rows == [
        {"warehouse": "south_east", "county": "Surrey", "units": 4.5},
        {"warehouse": None, "county": "Cardiff", "units": 2.0},
    ]
    sql, params = cursor.execute.call_args.args
    assert params == (date(2026, 5, 1), date(2026, 6, 1))
    assert "warehouse_count" in sql
