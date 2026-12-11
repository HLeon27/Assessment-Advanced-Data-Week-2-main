"""Helper functions used by the API routes in app.py."""
from datetime import date

from flask import jsonify


def error_response(message: str, status: int):
    """Return a JSON error with the given HTTP status."""
    return jsonify({"error": message}), status


def parse_quantity(value) -> int:
    """Return a positive integer quantity or raise ValueError."""
    if isinstance(value, bool):
        raise ValueError("quantity must be a whole number")
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value)
    if not isinstance(value, int):
        raise ValueError("quantity must be a whole number")
    if value <= 0:
        raise ValueError("quantity must be greater than zero")
    return value


def parse_sale_date(value) -> date:
    """Return the sale date (default today); it cannot be in the future."""
    if value in (None, ""):
        return date.today()
    try:
        sale_date = date.fromisoformat(str(value))
    except ValueError as error:
        raise ValueError("date must be in YYYY-MM-DD format") from error
    if sale_date > date.today():
        raise ValueError("date cannot be in the future")
    return sale_date
