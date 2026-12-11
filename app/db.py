"""Database connection helper."""
import psycopg2

from app.config import get_db_settings


def get_connection():
    """Open a new PostgreSQL connection using the configured settings."""
    return psycopg2.connect(**get_db_settings())
