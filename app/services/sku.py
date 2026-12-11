"""SKU conversion from the old PoS format to the modern internal format."""
import re

OLD_SKU = re.compile(r"^\d{8}$")
MODERN_SKU = re.compile(r"^C\d{8}000$")


def to_modern_sku(sku: str) -> str:
    """Return the modern SKU ('C' + 8 digits + '000') for an old or modern SKU.

    Raises:
        ValueError: if the SKU is in neither format.
    """
    cleaned = sku.strip().upper()
    if OLD_SKU.match(cleaned):
        return f"C{cleaned}000"
    if MODERN_SKU.match(cleaned):
        return cleaned
    raise ValueError(f"Invalid SKU: {sku!r}")
