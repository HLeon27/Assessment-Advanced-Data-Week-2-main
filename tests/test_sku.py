"""Tests for SKU conversion."""
import pytest

from app.services.sku import to_modern_sku


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("42816593", "C42816593000"),
        ("C42816593000", "C42816593000"),
        (" 42816593 ", "C42816593000"),
        ("c42816593000", "C42816593000"),
    ],
)
def test_converts_valid_skus(raw: str, expected: str) -> None:
    """Old 8-digit SKUs are converted; modern SKUs pass through."""
    assert to_modern_sku(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["", "1234567", "123456789", "ABCDEFGH", "C42816593", "C42816593999", "4281 6593"],
)
def test_rejects_invalid_skus(raw: str) -> None:
    """Anything that is neither old nor modern format is rejected."""
    with pytest.raises(ValueError):
        to_modern_sku(raw)
