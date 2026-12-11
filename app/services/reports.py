"""Assemble the report: period summary plus next-period forecast."""
from collections import defaultdict

from app.repository import (
    fetch_totals,
    fetch_units_by_warehouse_county,
    fetch_warehouses,
)
from app.services.forecast import TREND_CAP, build_allocation
from app.services.periods import Period


def _group_by_warehouse(rows: list) -> dict:
    """Return {warehouse: [county rows]} with None for unassigned sales."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["warehouse"]].append(
            {"county": row["county"], "units": round(row["units"], 2)}
        )
    for counties in grouped.values():
        counties.sort(key=lambda county: county["units"], reverse=True)
    return grouped


def _units(counties: list) -> float:
    """Total units across a list of county rows."""
    return round(sum(county["units"] for county in counties), 2)


def _share(units: float, total: int) -> float:
    """Percentage of the period's total units, 0 when there are none."""
    return round(units / total * 100, 1) if total else 0.0


def build_report(connection, period: Period) -> dict:
    """Return the summary for `period` and a forecast for the next one."""
    previous = period.previous()
    warehouses = fetch_warehouses(connection)
    totals = fetch_totals(connection, period.start, period.end_exclusive)
    current = _group_by_warehouse(
        fetch_units_by_warehouse_county(
            connection, period.start, period.end_exclusive
        )
    )
    before = _group_by_warehouse(
        fetch_units_by_warehouse_county(
            connection, previous.start, previous.end_exclusive
        )
    )

    forecast_rows = build_allocation(
        {name: _units(current.get(name, [])) for name in warehouses},
        {name: _units(before.get(name, [])) for name in warehouses},
    )
    trends = {row["warehouse"]: row for row in forecast_rows}

    unassigned_units = _units(current.get(None, []))
    return {
        "period": period.as_dict(),
        "totals": totals,
        "warehouses": [
            {
                "warehouse": name,
                "units": trends[name]["current_units"],
                "share_pct": _share(trends[name]["current_units"], totals["units"]),
                "previous_units": trends[name]["previous_units"],
                "trend_pct": trends[name]["trend_pct"],
                "counties": current.get(name, []),
            }
            for name in warehouses
        ],
        "unassigned": {
            "units": unassigned_units,
            "share_pct": _share(unassigned_units, totals["units"]),
            "counties": current.get(None, []),
        },
        "forecast": {
            "period": period.following().as_dict(),
            "method": (
                "Projected units = current units adjusted by the growth since "
                f"the previous period (capped at +/-{int(TREND_CAP * 100)}%). "
                "Allocation = each warehouse's share of projected units."
            ),
            "allocation": forecast_rows,
            "notes": [
                "trend_pct is null when the previous period had no demand; "
                "the projection then equals current units.",
                "A county served by several warehouses is split equally "
                "between them.",
                "Sales with no warehouse mapping are shown as unassigned and "
                "excluded from the allocation.",
            ],
        },
    }
