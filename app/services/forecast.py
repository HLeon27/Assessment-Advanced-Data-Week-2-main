"""Trend-based stock allocation forecast.

Deliberately simple and transparent: each warehouse's projected demand is its
current units adjusted by its growth since the previous period (capped), and
the recommended allocation is its share of total projected demand.
"""
TREND_CAP = 0.5


def build_allocation(current: dict, previous: dict) -> list:
    """Return one forecast row per warehouse, in the order of `current`.

    Args:
        current: units per warehouse in the reported period.
        previous: units per warehouse in the period before it.

    The trend is None when there was no previous demand. It is then treated
    as 0 in the projection. The projection uses the trend capped at +/-50%.
    """
    rows = []
    for warehouse, current_units in current.items():
        previous_units = previous.get(warehouse, 0)
        if previous_units > 0:
            trend = (current_units - previous_units) / previous_units
            capped = max(-TREND_CAP, min(TREND_CAP, trend))
        else:
            trend, capped = None, 0.0
        rows.append(
            {
                "warehouse": warehouse,
                "current_units": round(float(current_units), 2),
                "previous_units": round(float(previous_units), 2),
                "trend_pct": None if trend is None else round(trend * 100, 1),
                "projected_units": round(current_units * (1 + capped), 2),
            }
        )

    total = sum(row["projected_units"] for row in rows)
    for row in rows:
        share = row["projected_units"] / total * 100 if total else 0.0
        row["allocation_pct"] = round(share, 1)
    return rows
