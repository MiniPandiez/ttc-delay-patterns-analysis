"""Schema rules for raw TTC delay logs.

Column detection works from candidate names, so logs with different headers
can be read without code changes. Validation rules live here too, so they are
documented in one place.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

DATE_CANDIDATES = ("date", "datetime", "timestamp", "incident_date", "occurred_at", "report_date")
TIME_CANDIDATES = ("time", "incident_time", "occurred_time", "time_of_day")
ROUTE_CANDIDATES = ("route", "route_number", "line", "route_name", "vehicle_route")
LOCATION_CANDIDATES = ("location", "stop", "station", "station_name", "stop_name", "place", "area")
DELAY_CANDIDATES = ("delay_minutes", "delay_min", "minutes_delay", "delay", "delay_time", "minutes")
TYPE_CANDIDATES = ("incident_type", "type", "delay_type", "reason", "cause")

# A delay longer than a full day is treated as a data error, not a real delay.
MAX_PLAUSIBLE_DELAY_MINUTES = 24 * 60


class SchemaError(ValueError):
    """Raised when a file lacks the columns the pipeline requires."""


@dataclass(frozen=True)
class ColumnMap:
    """Actual column names found in a file, keyed by their role."""

    date: str
    delay: str
    time: str | None = None
    route: str | None = None
    location: str | None = None
    incident_type: str | None = None


def normalize_column_name(name: object) -> str:
    """Convert a header such as ' Delay (Minutes) ' into 'delay_minutes'."""
    value = re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower())
    return value.strip("_")


def _first_match(columns: set[str], candidates: Iterable[str]) -> str | None:
    return next((name for name in candidates if name in columns), None)


def detect_columns(columns: Iterable[str]) -> ColumnMap:
    """Map normalized column names to the roles the pipeline needs.

    Raises SchemaError if the date or delay column is missing. Those two are
    required, because a row without them cannot be analyzed.
    """
    available = set(columns)

    date = _first_match(available, DATE_CANDIDATES)
    if date is None:
        raise SchemaError(f"No date column found. Expected one of: {', '.join(DATE_CANDIDATES)}.")

    delay = _first_match(available, DELAY_CANDIDATES)
    if delay is None:
        raise SchemaError(f"No delay column found. Expected one of: {', '.join(DELAY_CANDIDATES)}.")

    return ColumnMap(
        date=date,
        delay=delay,
        time=_first_match(available, TIME_CANDIDATES),
        route=_first_match(available, ROUTE_CANDIDATES),
        location=_first_match(available, LOCATION_CANDIDATES),
        incident_type=_first_match(available, TYPE_CANDIDATES),
    )