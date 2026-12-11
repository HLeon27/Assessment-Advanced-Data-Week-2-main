"""Flask application and routes."""
import logging
from datetime import date

from flask import Flask, jsonify, request

from app.db import get_connection
from app.repository import record_sale
from app.services.periods import parse_period
from app.services.postcode import (
    InvalidPostcodeError,
    PostcodeServiceError,
    lookup_postcode,
)
from app.services.reports import build_report
from app.services.sku import to_modern_sku

logger = logging.getLogger(__name__)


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


def create_app() -> Flask:
    """Application factory."""
    app = Flask(__name__)

    @app.post("/log")
    def log_sale():
        """Record a sale from a postcode, SKU and quantity (JSON or form)."""
        payload = request.get_json(silent=True)
        if payload is None:
            payload = request.form.to_dict()
        if not isinstance(payload, dict):
            return error_response("Request body must be an object", 400)

        missing = [f for f in ("postcode", "sku", "quantity") if f not in payload]
        if missing:
            return error_response(f"Missing field(s): {', '.join(missing)}", 400)

        try:
            sku = to_modern_sku(str(payload["sku"]))
            quantity = parse_quantity(payload["quantity"])
            sale_date = parse_sale_date(payload.get("date"))
            county = lookup_postcode(str(payload["postcode"]))
        except (ValueError, InvalidPostcodeError) as error:
            return error_response(str(error), 400)
        except PostcodeServiceError as error:
            logger.error("Postcode lookup failed: %s", error)
            return error_response("Postcode lookup unavailable, try again", 503)

        connection = get_connection()
        try:
            sale_id = record_sale(connection, sale_date, sku, quantity, county)
        except Exception:  # pylint: disable=broad-exception-caught
            logger.exception("Failed to record sale")
            return error_response("Could not record sale", 500)
        finally:
            connection.close()

        return jsonify({"recorded": True, "sale_id": sale_id}), 201

    @app.get("/report")
    def report():
        """Summarise a month, quarter or year and forecast the next period."""
        try:
            period = parse_period(request.args)
        except ValueError as error:
            return error_response(str(error), 400)

        connection = get_connection()
        try:
            return jsonify(build_report(connection, period))
        except Exception:  # pylint: disable=broad-exception-caught
            logger.exception("Failed to build report")
            return error_response("Could not build report", 500)
        finally:
            connection.close()

    return app
