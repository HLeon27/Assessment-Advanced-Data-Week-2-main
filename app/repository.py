"""Database access for recording sales."""
import logging
from datetime import date

logger = logging.getLogger(__name__)


def record_sale(
    connection, sale_date: date, sku: str, quantity: int, county: dict
) -> int:
    """Insert a sale, creating the product and county on first use.

    A new county is linked to the warehouses mapped to its region in
    region_warehouse. Everything runs in one transaction.

    Returns:
        The id of the new sale.
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO product (sku) VALUES (%s) "
                "ON CONFLICT (sku) DO UPDATE SET sku = EXCLUDED.sku "
                "RETURNING id",
                (sku,),
            )
            product_id = cursor.fetchone()[0]

            cursor.execute(
                "INSERT INTO county (name, la_code) VALUES (%s, %s) "
                "ON CONFLICT (la_code) DO UPDATE SET name = EXCLUDED.name "
                "RETURNING id, (xmax = 0)",
                (county["name"], county["la_code"]),
            )
            county_id, county_is_new = cursor.fetchone()

            if county_is_new:
                cursor.execute(
                    "INSERT INTO county_warehouse (county_id, warehouse_id) "
                    "SELECT %s, warehouse_id FROM region_warehouse "
                    "WHERE region = %s ON CONFLICT DO NOTHING",
                    (county_id, county["region"]),
                )
                if cursor.rowcount == 0:
                    logger.warning(
                        "No warehouse mapped for region %r (county %s, %s); "
                        "sales there will be reported as unassigned",
                        county["region"],
                        county["name"],
                        county["la_code"],
                    )

            cursor.execute(
                "INSERT INTO sale (sale_date, product_id, county_id, quantity) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (sale_date, product_id, county_id, quantity),
            )
            sale_id = cursor.fetchone()[0]
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return sale_id


def fetch_warehouses(connection) -> list:
    """Return all warehouse names in a stable order."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT region FROM warehouse ORDER BY id")
        return [row[0] for row in cursor.fetchall()]


def fetch_totals(connection, start: date, end_exclusive: date) -> dict:
    """Return total units and order count for sales in [start, end_exclusive)."""
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT COALESCE(SUM(quantity), 0), COUNT(*) FROM sale "
            "WHERE sale_date >= %s AND sale_date < %s",
            (start, end_exclusive),
        )
        units, orders = cursor.fetchone()
    return {"units": int(units), "orders": int(orders)}


def fetch_units_by_warehouse_county(
    connection, start: date, end_exclusive: date
) -> list:
    """Return units per warehouse and county for sales in [start, end_exclusive).

    A county served by several warehouses has its units split equally between
    them. Counties with no warehouse are returned with warehouse None.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            "WITH county_share AS ("
            "    SELECT county_id, COUNT(*) AS warehouse_count "
            "    FROM county_warehouse GROUP BY county_id"
            ") "
            "SELECT w.region, c.name, "
            "       SUM(s.quantity::NUMERIC / COALESCE(cs.warehouse_count, 1)) "
            "FROM sale s "
            "JOIN county c ON c.id = s.county_id "
            "LEFT JOIN county_warehouse cw ON cw.county_id = c.id "
            "LEFT JOIN warehouse w ON w.id = cw.warehouse_id "
            "LEFT JOIN county_share cs ON cs.county_id = c.id "
            "WHERE s.sale_date >= %s AND s.sale_date < %s "
            "GROUP BY w.region, c.name "
            "ORDER BY w.region, c.name",
            (start, end_exclusive),
        )
        rows = cursor.fetchall()
    return [
        {"warehouse": warehouse, "county": county, "units": float(units)}
        for warehouse, county, units in rows
    ]
