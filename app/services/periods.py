"""Report periods (month, quarter or year) and navigation between them."""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Mapping

MIN_YEAR = 2000
MAX_YEAR = 2100
MONTHS_PER_KIND = {"month": 1, "quarter": 3, "year": 12}


@dataclass(frozen=True)
class Period:
    """A calendar month, quarter or year.

    `number` is the month (1-12), the quarter (1-4) or 1 for a year.
    """

    kind: str
    year: int
    number: int

    @property
    def _size(self) -> int:
        """Length of the period in months."""
        return MONTHS_PER_KIND[self.kind]

    @property
    def _start_index(self) -> int:
        """Months since year 0 at which the period starts."""
        return self.year * 12 + (self.number - 1) * self._size

    @property
    def start(self) -> date:
        """First day of the period."""
        return date(self._start_index // 12, self._start_index % 12 + 1, 1)

    @property
    def end_exclusive(self) -> date:
        """First day after the period."""
        return self.following().start

    @property
    def end(self) -> date:
        """Last day of the period."""
        return self.end_exclusive - timedelta(days=1)

    @property
    def label(self) -> str:
        """Short label such as 2026-05, 2026-Q2 or 2026."""
        if self.kind == "month":
            return f"{self.year}-{self.number:02d}"
        if self.kind == "quarter":
            return f"{self.year}-Q{self.number}"
        return str(self.year)

    def shift(self, periods: int) -> "Period":
        """Return the period `periods` steps away (negative goes back)."""
        index = self._start_index + periods * self._size
        year, offset = divmod(index, 12)
        return Period(self.kind, year, offset // self._size + 1)

    def previous(self) -> "Period":
        """Return the period immediately before this one."""
        return self.shift(-1)

    def following(self) -> "Period":
        """Return the period immediately after this one."""
        return self.shift(1)

    def as_dict(self) -> dict:
        """Return a JSON-friendly description of the period."""
        return {
            "label": self.label,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
        }


def _parse_int(args: Mapping[str, str], name: str, low: int, high: int):
    """Return an optional integer argument within [low, high]."""
    raw = args.get(name)
    if raw is None:
        return None
    if not raw.strip().isdigit():
        raise ValueError(f"{name} must be a whole number")
    value = int(raw)
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


def parse_period(args: Mapping[str, str]) -> Period:
    """Build a Period from ?month=&year=, ?quarter=&year= or ?year=.

    Raises:
        ValueError: if the arguments are missing, conflicting or out of range.
    """
    year = _parse_int(args, "year", MIN_YEAR, MAX_YEAR)
    month = _parse_int(args, "month", 1, 12)
    quarter = _parse_int(args, "quarter", 1, 4)

    if year is None:
        raise ValueError("year is required")
    if month is not None and quarter is not None:
        raise ValueError("use either month or quarter, not both")
    if month is not None:
        return Period("month", year, month)
    if quarter is not None:
        return Period("quarter", year, quarter)
    return Period("year", year, 1)
