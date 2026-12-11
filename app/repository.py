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
