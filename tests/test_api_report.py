"""Tests for the /report endpoint."""
from unittest.mock import patch

import pytest

from app.main import create_app


@pytest.fixture(name="client")
def client_fixture():
    """Flask test client."""
    app = create_app()
    app.testing = True
    return app.test_client()


@pytest.fixture(name="deps")
def deps_fixture():
    """Patch the connection and report builder used by /report."""
    with patch("app.main.get_connection") as get_connection, patch(
        "app.main.build_report"
    ) as build:
        build.return_value = {"period": {"label": "2026-05"}}
        yield {"connection": get_connection, "build": build}


@pytest.mark.parametrize(
    ("query", "label"),
    [
        ("month=5&year=2026", "2026-05"),
        ("quarter=2&year=2026", "2026-Q2"),
        ("year=2026", "2026"),
    ],
)
def test_report_builds_requested_period(client, deps, query: str, label: str) -> None:
    """Each URL shape selects the matching period."""
    response = client.get(f"/report?{query}")

    assert response.status_code == 200
    assert response.get_json() == {"period": {"label": "2026-05"}}
    connection, period = deps["build"].call_args.args
    assert connection is deps["connection"].return_value
    assert period.label == label
    deps["connection"].return_value.close.assert_called_once()


@pytest.mark.parametrize(
    "query", ["", "month=5", "month=13&year=2026", "month=5&quarter=2&year=2026"]
)
def test_report_rejects_bad_arguments(client, deps, query: str) -> None:
    """Invalid or missing arguments return 400 and do not touch the database."""
    response = client.get(f"/report?{query}")

    assert response.status_code == 400
    assert "error" in response.get_json()
    deps["connection"].assert_not_called()


def test_report_database_failure_returns_500(client, deps) -> None:
    """Failures are reported cleanly and the connection is still closed."""
    deps["build"].side_effect = RuntimeError("boom")

    response = client.get("/report?year=2026")

    assert response.status_code == 500
    deps["connection"].return_value.close.assert_called_once()


def test_report_is_read_only(client) -> None:
    """Only GET is allowed."""
    assert client.post("/report?year=2026").status_code == 405
