"""Tests for the Flask API."""
from datetime import date, timedelta
from unittest.mock import patch

import pytest

from app.main import create_app
from app.services.postcode import InvalidPostcodeError, PostcodeServiceError

COUNTY = {"name": "Surrey", "la_code": "E10000030", "region": "South East"}
VALID = {"postcode": "GU1 1AA", "sku": "42816593", "quantity": 2}


@pytest.fixture(name="client")
def client_fixture():
    """Flask test client."""
    app = create_app()
    app.testing = True
    return app.test_client()


@pytest.fixture(name="deps")
def deps_fixture():
    """Patch lookup, connection and repository used by /log."""
    with patch("app.main.lookup_postcode") as lookup, patch(
        "app.main.get_connection"
    ) as get_connection, patch("app.main.record_sale") as record:
        lookup.return_value = COUNTY
        record.return_value = 42
        yield {"lookup": lookup, "connection": get_connection, "record": record}


def test_log_success_records_sale(client, deps) -> None:
    """A valid request records the sale with the modern SKU and today's date."""
    response = client.post("/log", json=VALID)

    assert response.status_code == 201
    assert response.get_json() == {"recorded": True, "sale_id": 42}
    deps["record"].assert_called_once_with(
        deps["connection"].return_value, date.today(), "C42816593000", 2, COUNTY
    )
    deps["connection"].return_value.close.assert_called_once()


def test_log_accepts_form_data(client, deps) -> None:
    """Form-encoded submissions work as well as JSON."""
    response = client.post("/log", data={**VALID, "quantity": "2"})

    assert response.status_code == 201
    assert deps["record"].call_args.args[3] == 2


def test_log_accepts_explicit_past_date(client, deps) -> None:
    """Back-entered paper forms can supply the sale date."""
    response = client.post("/log", json={**VALID, "date": "2026-05-01"})

    assert response.status_code == 201
    assert deps["record"].call_args.args[1] == date(2026, 5, 1)


@pytest.mark.parametrize(
    "payload",
    [
        {k: v for k, v in VALID.items() if k != "postcode"},
        {k: v for k, v in VALID.items() if k != "sku"},
        {k: v for k, v in VALID.items() if k != "quantity"},
        {**VALID, "sku": "123"},
        {**VALID, "quantity": 0},
        {**VALID, "quantity": -1},
        {**VALID, "quantity": "abc"},
        {**VALID, "quantity": 1.5},
        {**VALID, "quantity": True},
        {**VALID, "date": "not-a-date"},
        {**VALID, "date": (date.today() + timedelta(days=1)).isoformat()},
    ],
)
def test_log_rejects_bad_input(client, deps, payload: dict) -> None:
    """Invalid input returns 400 and records nothing."""
    response = client.post("/log", json=payload)

    assert response.status_code == 400
    assert "error" in response.get_json()
    deps["record"].assert_not_called()


def test_log_rejects_non_object_body(client, deps) -> None:
    """A body that is not a JSON object is a client error."""
    response = client.post("/log", json=[1, 2])

    assert response.status_code == 400
    deps["record"].assert_not_called()


def test_log_rejects_invalid_postcode(client, deps) -> None:
    """An invalid postcode returns 4xx and nothing is logged."""
    deps["lookup"].side_effect = InvalidPostcodeError("bad")

    response = client.post("/log", json=VALID)

    assert response.status_code == 400
    deps["record"].assert_not_called()


def test_log_reports_lookup_outage(client, deps) -> None:
    """If postcodes.io is unavailable the sale is not recorded (503)."""
    deps["lookup"].side_effect = PostcodeServiceError("down")

    response = client.post("/log", json=VALID)

    assert response.status_code == 503
    deps["record"].assert_not_called()


def test_log_closes_connection_on_database_error(client, deps) -> None:
    """Database failures return 500 and still close the connection."""
    deps["record"].side_effect = RuntimeError("boom")

    response = client.post("/log", json=VALID)

    assert response.status_code == 500
    deps["connection"].return_value.close.assert_called_once()


def test_log_only_allows_post(client) -> None:
    """GET must not be able to write data."""
    assert client.get("/log").status_code == 405
