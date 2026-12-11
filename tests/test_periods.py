"""Tests for report period parsing and navigation."""
from datetime import date

import pytest

from app.services.periods import parse_period


@pytest.mark.parametrize(
    ("args", "label", "start", "end"),
    [
        ({"month": "5", "year": "2026"}, "2026-05", date(2026, 5, 1), date(2026, 5, 31)),
        ({"month": "2", "year": "2028"}, "2028-02", date(2028, 2, 1), date(2028, 2, 29)),
        ({"quarter": "2", "year": "2026"}, "2026-Q2", date(2026, 4, 1), date(2026, 6, 30)),
        ({"year": "2026"}, "2026", date(2026, 1, 1), date(2026, 12, 31)),
    ],
)
def test_parse_valid_periods(args: dict, label: str, start: date, end: date) -> None:
    """Month, quarter and year requests map to the right date range."""
    period = parse_period(args)

    assert period.label == label
    assert period.start == start
    assert period.end == end


@pytest.mark.parametrize(
    ("args", "previous", "following"),
    [
        ({"month": "1", "year": "2026"}, "2025-12", "2026-02"),
        ({"month": "12", "year": "2026"}, "2026-11", "2027-01"),
        ({"quarter": "1", "year": "2026"}, "2025-Q4", "2026-Q2"),
        ({"quarter": "4", "year": "2026"}, "2026-Q3", "2027-Q1"),
        ({"year": "2026"}, "2025", "2027"),
    ],
)
def test_previous_and_following(args: dict, previous: str, following: str) -> None:
    """Neighbouring periods have the same length and roll over years."""
    period = parse_period(args)

    assert period.previous().label == previous
    assert period.following().label == following


def test_end_exclusive_is_day_after_end() -> None:
    """The exclusive bound is the first day of the next period."""
    period = parse_period({"quarter": "4", "year": "2026"})

    assert period.end_exclusive == date(2027, 1, 1)


def test_as_dict_uses_iso_dates() -> None:
    """The serialised period is JSON friendly."""
    period = parse_period({"month": "5", "year": "2026"})

    assert period.as_dict() == {
        "label": "2026-05",
        "start": "2026-05-01",
        "end": "2026-05-31",
    }


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"month": "5"},
        {"quarter": "2"},
        {"month": "13", "year": "2026"},
        {"month": "0", "year": "2026"},
        {"quarter": "5", "year": "2026"},
        {"quarter": "0", "year": "2026"},
        {"month": "5", "quarter": "2", "year": "2026"},
        {"year": "abc"},
        {"year": "1999"},
        {"year": "2101"},
        {"month": "x", "year": "2026"},
        {"month": "", "year": "2026"},
    ],
)
def test_parse_invalid_periods(args: dict) -> None:
    """Missing, conflicting or out-of-range arguments are rejected."""
    with pytest.raises(ValueError):
        parse_period(args)
