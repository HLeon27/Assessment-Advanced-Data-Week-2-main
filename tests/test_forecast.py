"""Tests for the trend-based allocation forecast."""
import pytest

from app.services.forecast import build_allocation


def by_name(rows: list[dict]) -> dict:
    """Index allocation rows by warehouse."""
    return {row["warehouse"]: row for row in rows}


def test_growth_is_capped_and_shares_sum_to_100() -> None:
    """A doubling is reported as +100% but projected with the +50% cap."""
    rows = by_name(
        build_allocation({"a": 100, "b": 100}, {"a": 50, "b": 100})
    )

    assert rows["a"]["trend_pct"] == 100.0
    assert rows["a"]["projected_units"] == 150.0
    assert rows["b"]["trend_pct"] == 0.0
    assert rows["a"]["allocation_pct"] == 60.0
    assert rows["b"]["allocation_pct"] == 40.0


def test_decline_is_capped() -> None:
    """A fall larger than the cap is limited to -50% in the projection."""
    rows = by_name(
        build_allocation({"a": 100, "b": 100}, {"a": 400, "b": 100})
    )

    assert rows["a"]["trend_pct"] == -75.0
    assert rows["a"]["projected_units"] == 50.0
    assert rows["a"]["allocation_pct"] == pytest.approx(33.3, abs=0.05)


def test_no_previous_data_means_no_trend() -> None:
    """Without history the trend is unknown and the projection equals current."""
    rows = by_name(build_allocation({"a": 80, "b": 20}, {"a": 0}))

    assert rows["a"]["trend_pct"] is None
    assert rows["b"]["trend_pct"] is None
    assert rows["a"]["projected_units"] == 80.0
    assert rows["a"]["allocation_pct"] == 80.0


def test_all_zero_demand_allocates_nothing() -> None:
    """No demand yields 0% everywhere instead of dividing by zero."""
    rows = build_allocation({"a": 0, "b": 0}, {"a": 0, "b": 0})

    assert [row["allocation_pct"] for row in rows] == [0.0, 0.0]


def test_preserves_warehouse_order_and_current_inputs() -> None:
    """Rows follow input order and expose the inputs for manual adjustment."""
    rows = build_allocation({"b": 10, "a": 30}, {"a": 30, "b": 10})

    assert [row["warehouse"] for row in rows] == ["b", "a"]
    assert rows[0]["current_units"] == 10.0
    assert rows[0]["previous_units"] == 10.0
