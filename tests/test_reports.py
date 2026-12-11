"""Tests for report assembly (repository functions are mocked)."""
from unittest.mock import MagicMock, patch

import pytest

from app.services.periods import parse_period
from app.services.reports import build_report

CURRENT_ROWS = [
    {"warehouse": "south_east", "county": "Surrey", "units": 4.0},
    {"warehouse": "south_east", "county": "Hampshire", "units": 2.0},
    {"warehouse": "north_east", "county": "Hull", "units": 2.0},
    {"warehouse": None, "county": "Cardiff", "units": 2.0},
]
PREVIOUS_ROWS = [
    {"warehouse": "south_east", "county": "Surrey", "units": 3.0},
    {"warehouse": "north_east", "county": "Hull", "units": 2.0},
]


@pytest.fixture(name="repo")
def repo_fixture():
    """Patch the repository functions used by the report builder."""
    with patch("app.services.reports.fetch_warehouses") as warehouses, patch(
        "app.services.reports.fetch_totals"
    ) as totals, patch(
        "app.services.reports.fetch_units_by_warehouse_county"
    ) as units:
        warehouses.return_value = ["north_east", "south_east", "london"]
        totals.return_value = {"units": 10, "orders": 4}
        units.side_effect = [CURRENT_ROWS, PREVIOUS_ROWS]
        yield {"warehouses": warehouses, "totals": totals, "units": units}


def make_report(repo) -> tuple[dict, MagicMock]:
    """Build a May 2026 report with a mocked connection."""
    del repo  # only needed so the repository patches are active
    connection = MagicMock()
    period = parse_period({"month": "5", "year": "2026"})
    return build_report(connection, period), connection


def test_report_queries_current_then_previous_period(repo) -> None:
    """Data is read for the requested period and the one before it."""
    report, connection = make_report(repo)

    period = parse_period({"month": "5", "year": "2026"})
    previous = period.previous()
    calls = repo["units"].call_args_list
    assert calls[0].args == (connection, period.start, period.end_exclusive)
    assert calls[1].args == (connection, previous.start, previous.end_exclusive)
    assert report["period"]["label"] == "2026-05"


def test_report_totals_and_warehouse_rows(repo) -> None:
    """Every warehouse appears, with units, share, trend and counties."""
    report, _ = make_report(repo)

    assert report["totals"] == {"units": 10, "orders": 4}
    rows = {row["warehouse"]: row for row in report["warehouses"]}
    assert list(rows) == ["north_east", "south_east", "london"]
    south_east = rows["south_east"]
    assert south_east["units"] == 6.0
    assert south_east["share_pct"] == 60.0
    assert south_east["previous_units"] == 3.0
    assert south_east["trend_pct"] == 100.0
    assert south_east["counties"] == [
        {"county": "Surrey", "units": 4.0},
        {"county": "Hampshire", "units": 2.0},
    ]
    assert rows["london"]["units"] == 0.0
    assert rows["london"]["counties"] == []


def test_report_lists_unassigned_sales(repo) -> None:
    """Sales without a warehouse are shown separately so totals reconcile."""
    report, _ = make_report(repo)

    assert report["unassigned"] == {
        "units": 2.0,
        "share_pct": 20.0,
        "counties": [{"county": "Cardiff", "units": 2.0}],
    }


def test_report_forecast_targets_next_period(repo) -> None:
    """The forecast covers the following period and excludes unassigned sales."""
    report, _ = make_report(repo)

    forecast = report["forecast"]
    assert forecast["period"]["label"] == "2026-06"
    allocation = {row["warehouse"]: row for row in forecast["allocation"]}
    assert set(allocation) == {"north_east", "south_east", "london"}
    assert sum(row["allocation_pct"] for row in allocation.values()) == pytest.approx(
        100.0, abs=0.2
    )
    assert allocation["london"]["allocation_pct"] == 0.0
    assert "unassigned" in forecast["notes"][-1].lower()


def test_report_handles_period_without_sales() -> None:
    """An empty period yields zeros, not errors."""
    with patch("app.services.reports.fetch_warehouses") as warehouses, patch(
        "app.services.reports.fetch_totals"
    ) as totals, patch(
        "app.services.reports.fetch_units_by_warehouse_county"
    ) as units:
        warehouses.return_value = ["north_east"]
        totals.return_value = {"units": 0, "orders": 0}
        units.side_effect = [[], []]

        report = build_report(MagicMock(), parse_period({"year": "2026"}))

    assert report["warehouses"][0]["share_pct"] == 0.0
    assert report["unassigned"]["units"] == 0.0
    assert report["forecast"]["allocation"][0]["allocation_pct"] == 0.0
