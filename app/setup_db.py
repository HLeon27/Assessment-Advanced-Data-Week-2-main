"""Create the database schema and load reference data.

Usage: python -m app.setup_db
"""
from pathlib import Path

from app.db import get_connection

DB_DIR = Path(__file__).resolve().parent.parent / "db"


def run_sql_file(connection, path: Path) -> None:
    """Execute every statement in a SQL file and commit."""
    with connection.cursor() as cursor:
        cursor.execute(path.read_text(encoding="utf-8"))
    connection.commit()


def main() -> None:
    """Apply the schema, then the seed data. Safe to run repeatedly."""
    connection = get_connection()
    try:
        run_sql_file(connection, DB_DIR / "schema.sql")
        run_sql_file(connection, DB_DIR / "seed.sql")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
