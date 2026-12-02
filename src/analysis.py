"""Aggregations that drive the summary numbers and the charts."""

from __future__ import annotations

import pandas as pd


def summarize_delay_patterns(df: pd.DataFrame) -> dict:
    """Return headline delay metrics. Missing routes and locations are skipped."""
    delays = df["delay_minutes"]
    summary: dict = {
        "total_records": int(len(df)),
        "average_delay_minutes": float(delays.mean()),
        "median_delay_minutes": float(delays.median()),
        "max_delay_minutes": float(delays.max()),
    }

    hourly = df.groupby("hour")["delay_minutes"].mean().sort_values(ascending=False)
    summary["peak_delay_hour"] = int(hourly.index[0])
    summary["peak_delay_hour_avg"] = float(hourly.iloc[0])

    by_route = df.dropna(subset=["route"]).groupby("route")["delay_minutes"].mean()
    by_route = by_route.sort_values(ascending=False)
    summary["top_route"] = str(by_route.index[0]) if not by_route.empty else None
    summary["top_route_delay"] = float(by_route.iloc[0]) if not by_route.empty else None

    locations = df["location"].dropna().value_counts()
    summary["top_location"] = str(locations.index[0]) if not locations.empty else None
    summary["top_location_count"] = int(locations.iloc[0]) if not locations.empty else 0

    return summary


def _delay_stats(frame: pd.DataFrame, key: str) -> pd.DataFrame:
    return (
        frame.groupby(key)
        .agg(
            avg_delay_minutes=("delay_minutes", "mean"),
            median_delay_minutes=("delay_minutes", "median"),
            record_count=("delay_minutes", "size"),
        )
        .reset_index()
        .sort_values("avg_delay_minutes", ascending=False)
        .reset_index(drop=True)
    )


def compute_time_series_metrics(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Group delays by hour, weekday, route, and location for charting."""
    hourly = _delay_stats(df, "hour").sort_values("hour").reset_index(drop=True)
    daily = _delay_stats(df, "day_of_week")
    route = _delay_stats(df.dropna(subset=["route"]), "route")
    location = _delay_stats(df.dropna(subset=["location"]), "location")

    return {
        "hourly_delay": hourly,
        "daily_delay": daily,
        "route_delay": route,
        "location_delay": location,
    }