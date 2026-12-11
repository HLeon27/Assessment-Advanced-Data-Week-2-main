"""Application configuration read from environment variables."""
import os

from dotenv import load_dotenv

REQUIRED_VARS = ("DB_NAME", "DB_USER")


def get_db_settings() -> dict:
    """Return psycopg2 connection settings from the environment (.env supported).

    Raises:
        RuntimeError: if a required variable is not set.
    """
    load_dotenv()
    for name in REQUIRED_VARS:
        if not os.getenv(name):
            raise RuntimeError(f"Missing required environment variable: {name}")

    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.environ["DB_NAME"],
        "user": os.environ["DB_USER"],
        "password": os.getenv("DB_PASSWORD") or None,
    }
