"""Tests for the schema/seed runner and the SQL files it executes."""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.setup_db import DB_DIR, main, run_sql_file

SCHEMA = (DB_DIR / "schema.sql").read_text(encoding="utf-8")
SEED = (DB_DIR / "seed.sql").read_text(encoding="utf-8")


def test_run_sql_file_executes_and_commits(
    mock_connection: MagicMock, tmp_path: Path
) -> None:
    """The file contents are executed and committed."""
    sql_file = tmp_path / "x.sql"
    sql_file.write_text("SELECT 1;", encoding="utf-8")

    run_sql_file(mock_connection, sql_file)

    cursor = mock_connection.cursor.return_value.__enter__.return_value
    cursor.execute.assert_called_once_with("SELECT 1;")
    mock_connection.commit.assert_called_once()


@patch("app.setup_db.get_connection")
def test_main_runs_schema_then_seed(
    mock_get_connection: MagicMock, mock_connection: MagicMock
) -> None:
    """Schema is applied before seed data, and the connection is closed."""
    mock_get_connection.return_value = mock_connection

    main()

    cursor = mock_connection.cursor.return_value.__enter__.return_value
    executed = [call.args[0] for call in cursor.execute.call_args_list]
    assert executed == [SCHEMA, SEED]
    mock_connection.close.assert_called_once()


@patch("app.setup_db.get_connection")
def test_main_closes_connection_on_error(
    mock_get_connection: MagicMock, mock_connection: MagicMock
) -> None:
    """The connection is closed even when SQL fails."""
    mock_get_connection.return_value = mock_connection
    cursor = mock_connection.cursor.return_value.__enter__.return_value
    cursor.execute.side_effect = RuntimeError("boom")

    with pytest.raises(RuntimeError):
        main()

    mock_connection.close.assert_called_once()


@pytest.mark.parametrize(
    "fragment",
    [
        "CREATE TABLE IF NOT EXISTS warehouse",
        "CREATE TABLE IF NOT EXISTS county ",
        "CREATE TABLE IF NOT EXISTS county_warehouse",
        "CREATE TABLE IF NOT EXISTS region_warehouse",
        "CREATE TABLE IF NOT EXISTS product",
        "CREATE TABLE IF NOT EXISTS sale ",
        "CHECK (quantity > 0)",
        "CHECK (sale_date <= CURRENT_DATE)",
        "la_code TEXT NOT NULL UNIQUE",
        "PRIMARY KEY (county_id, warehouse_id)",
        "CREATE INDEX IF NOT EXISTS idx_sale_sale_date",
    ],
)
def test_schema_defines_expected_objects(fragment: str) -> None:
    """The schema declares the agreed tables and constraints."""
    assert fragment in SCHEMA


@pytest.mark.parametrize(
    "warehouse",
    ["north_east", "south_east", "south_west", "london", "north_west"],
)
def test_seed_contains_warehouses(warehouse: str) -> None:
    """All five warehouses are seeded."""
    assert f"('{warehouse}')" in SEED


def test_seed_maps_yorkshire_to_north_east() -> None:
    """Yorkshire and The Humber is served by the north_east warehouse."""
    assert "('Yorkshire and The Humber', 'north_east')" in SEED


def test_sql_files_are_idempotent() -> None:
    """Re-running setup must not fail or duplicate rows."""
    assert "ON CONFLICT DO NOTHING" in SEED
    assert SCHEMA.count("CREATE TABLE") == SCHEMA.count("CREATE TABLE IF NOT EXISTS")
