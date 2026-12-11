"""Flask API routes."""
import logging

from flask import Flask, jsonify, request

from app.api_functions import (
    check_database,
    error_response,
    parse_quantity,
    parse_sale_date,
)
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

app = Flask(__name__)


@app.get("/")
def index():
    """Welcome message listing the available endpoints."""
    return jsonify(
        {
            "message": "Welcome to Pangolin Protections API",
            "endpoints": {
                "POST /log": "Record a sale (postcode, sku, quantity, optional date)",
                "GET /health": "Check the API and its database are up",
                "GET /report": (
                    "Sales summary and forecast "
                    "(?month=&year=, ?quarter=&year= or ?year=)"
                ),
            },
        }
    )


@app.get("/health")
def health():
    """Report whether the API can reach its database."""
    if check_database():
        return jsonify({"status": "ok", "database": "up"})
    return jsonify({"status": "unavailable", "database": "down"}), 503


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
