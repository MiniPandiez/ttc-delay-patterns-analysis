"""Load raw TTC delay logs and turn them into a validated analysis table."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .schema import MAX_PLAUSIBLE_DELAY_MINUTES, detect_columns, normalize_column_name

MISSING_TOKENS = ["", "nan", "NaN", "None", "null"]


class EmptyDatasetError(ValueError):
    """Raised when no rows survive validation."""


@dataclass
class QualityReport:
    """What the pipeline kept and why it rejected the rest."""

    rows_in: int
    rows_out: int
    rejected: dict[str, int] = field(default_factory=dict)
    missing_route: int = 0
    missing_location: int = 0

    @property
    def rows_rejected(self) -> int:
        return self.rows_in - self.rows_out

    def to_dict(self) -> dict:
        return {**asdict(self), "rows_rejected": self.rows_rejected}


def load_raw(path: str | Path) -> pd.DataFrame:
    """Read a CSV as text, so every value is validated explicitly."""
    raw = pd.read_csv(path, dtype=str)
    raw.columns = [normalize_column_name(name) for name in raw.columns]
    return raw


def _clean_text(series: pd.Series) -> pd.Series:
    """Strip whitespace and turn placeholder tokens into real missing values."""
    text = series.str.strip()
    return text.mask(text.isin(MISSING_TOKENS))


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, QualityReport]:
    """Validate raw rows, reject bad ones with a reason, and return the rest.

    Rows with a missing delay are rejected rather than filled with zero.
    A zero fill would pull averages down and hide missing data.
    """
    cols = detect_columns(raw.columns)
    index = raw.index

    date_text = _clean_text(raw[cols.date])
    if cols.time is not None:
        time_text = _clean_text(raw[cols.time]).fillna("")
        timestamp = pd.to_datetime(date_text.str.cat(time_text, sep=" "), errors="coerce")
    else:
        timestamp = pd.to_datetime(date_text, errors="coerce")

    delay = pd.to_numeric(
        raw[cols.delay].str.replace(",", "", regex=False).str.strip(),
        errors="coerce",
    )

    def optional(column: str | None) -> pd.Series:
        if column is None:
            return pd.Series(np.nan, index=index, dtype="object")
        return _clean_text(raw[column])

    frame = pd.DataFrame(
        {
            "timestamp": timestamp,
            "delay_minutes": delay,
            "route": optional(cols.route),
            "location": optional(cols.location),
            "incident_type": optional(cols.incident_type),
        },
        index=index,
    )

    checks = [
        ("unparseable_timestamp", timestamp.isna()),
        ("missing_delay", delay.isna()),
        ("negative_delay", delay < 0),
        ("implausible_delay", delay > MAX_PLAUSIBLE_DELAY_MINUTES),
    ]

    keep = pd.Series(True, index=index)
    rejected: dict[str, int] = {}
    for reason, bad in checks:
        hits = bad.astype(bool) & keep
        rejected[reason] = int(hits.sum())
        keep &= ~hits

    if not keep.any():
        raise EmptyDatasetError("No rows passed validation; check the file's date and delay columns.")

    clean_frame = frame.loc[keep].sort_values("timestamp", kind="stable").reset_index(drop=True)
    clean_frame["year"] = clean_frame["timestamp"].dt.year
    clean_frame["month"] = clean_frame["timestamp"].dt.month
    clean_frame["hour"] = clean_frame["timestamp"].dt.hour
    clean_frame["day_of_week"] = clean_frame["timestamp"].dt.day_name()

    report = QualityReport(
        rows_in=len(raw),
        rows_out=len(clean_frame),
        rejected={reason: count for reason, count in rejected.items() if count},
        missing_route=int(clean_frame["route"].isna().sum()),
        missing_location=int(clean_frame["location"].isna().sum()),
    )
    return clean_frame, report