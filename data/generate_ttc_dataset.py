"""Generate a synthetic TTC-style delay log for demos and tests.

The records are synthetic. Peak-hour, weekend, and route effects are built in,
so the analysis has real structure to recover. Output is reproducible for a
given seed.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROUTES = [
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "10",
    "11", "12", "14", "20", "22", "30", "32", "41", "43", "51",
    "52", "54", "61", "63", "65", "66", "67", "70", "75", "80",
]
ROUTE_WEIGHTS = np.array([
    0.08, 0.06, 0.09, 0.07, 0.05, 0.04, 0.03, 0.02, 0.04, 0.05,
    0.04, 0.05, 0.06, 0.03, 0.04, 0.03, 0.02, 0.04, 0.03, 0.05,
    0.04, 0.05, 0.06, 0.04, 0.03, 0.02, 0.04, 0.03, 0.05, 0.04,
])

LOCATIONS = [
    "Downtown Station", "Union Station", "St. Clair West", "Jane Station",
    "Bloor-Yonge", "Scarborough Centre", "North York Centre", "King Station",
    "Roncesvalles", "Spadina Station", "Eglinton West", "Keele Station",
    "Dundas West", "Islington Station", "Old Mill", "Warden Station",
    "Kennedy Station", "Sheppard West", "Main Street", "Broadview Station",
]
DOWNTOWN_ROUTES = frozenset({"1", "2", "3", "5", "7", "9", "11", "14", "30", "41", "51", "61", "75"})
DOWNTOWN_LOCATIONS = ["Downtown Station", "Union Station", "Bloor-Yonge", "King Station", "Spadina Station", "Dundas West"]
SUBURBAN_ROUTES = frozenset({"4", "8", "20", "22", "43", "52", "54", "63", "65", "66", "67", "70", "80"})
SUBURBAN_LOCATIONS = ["Scarborough Centre", "North York Centre", "Kennedy Station", "Warden Station", "Jane Station", "Eglinton West"]
BOOSTED_ROUTES = frozenset({"1", "2", "3", "5", "7", "9", "30", "41", "61", "75"})

INCIDENT_TYPES = [
    "Signal Delay", "Passenger Activity", "Mechanical Issue", "Weather",
    "Track Blockage", "Vehicle Breakdown", "Crowding", "Road Work",
]
INCIDENT_PROBS = [0.22, 0.18, 0.14, 0.10, 0.12, 0.08, 0.10, 0.06]

PEAK_HOURS = [6, 7, 8, 9, 15, 16, 17, 18]


def generate_ttc_delay_dataset(
    output_path: str | Path,
    n_rows: int = 120_000,
    seed: int = 42,
) -> pd.DataFrame:
    """Write a synthetic delay log to output_path and return it as a DataFrame."""
    if n_rows <= 0:
        raise ValueError("n_rows must be positive")

    rng = np.random.default_rng(seed)

    dates = pd.Timestamp("2023-01-01") + pd.to_timedelta(rng.integers(0, 730, size=n_rows), unit="D")

    # 22% morning peak, 28% evening peak, 50% spread across the day.
    period = rng.choice(3, size=n_rows, p=[0.22, 0.28, 0.50])
    hours = np.where(
        period == 0,
        rng.integers(6, 10, size=n_rows),
        np.where(period == 1, rng.integers(15, 19, size=n_rows), rng.integers(0, 24, size=n_rows)),
    )
    minutes = rng.integers(0, 60, size=n_rows)
    times = [f"{h:02d}:{m:02d}:00" for h, m in zip(hours, minutes)]

    routes = rng.choice(ROUTES, size=n_rows, p=ROUTE_WEIGHTS / ROUTE_WEIGHTS.sum())

    downtown = np.isin(routes, sorted(DOWNTOWN_ROUTES))
    suburban = np.isin(routes, sorted(SUBURBAN_ROUTES))
    locations = np.empty(n_rows, dtype=object)
    for mask, pool in (
        (downtown, DOWNTOWN_LOCATIONS),
        (suburban, SUBURBAN_LOCATIONS),
        (~(downtown | suburban), LOCATIONS),
    ):
        locations[mask] = rng.choice(pool, size=int(mask.sum()))

    # Peak-hour trips run about 50% longer on average than off-peak trips.
    peak = np.isin(hours, PEAK_HOURS)
    base_delay = rng.integers(2, 12, size=n_rows) + 0.4 * rng.integers(0, 20, size=n_rows)
    delay = base_delay * np.where(peak, 1.5, 1.0) + rng.normal(0, 5, size=n_rows)
    delay = np.where(np.isin(routes, sorted(BOOSTED_ROUTES)), delay * 1.25, delay)
    weekend = np.asarray(dates.day_of_week) >= 5
    delay = delay * np.where(weekend, 0.85, 1.0)
    delay = np.clip(delay, 1, 90).round(1)

    incident_type = rng.choice(INCIDENT_TYPES, size=n_rows, p=INCIDENT_PROBS)

    data = pd.DataFrame({
        "date": np.asarray(dates.strftime("%Y-%m-%d")),
        "time": times,
        "route": routes,
        "location": locations,
        "delay_minutes": delay,
        "incident_type": incident_type,
    })
    data = data.sort_values(["date", "time"], kind="stable").reset_index(drop=True)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output_path, index=False)
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic TTC delay dataset.")
    parser.add_argument("--rows", type=int, default=120_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="data/ttc_delay_logs.csv")
    args = parser.parse_args()

    dataset = generate_ttc_delay_dataset(args.output, n_rows=args.rows, seed=args.seed)
    print(f"Wrote {len(dataset):,} synthetic rows to {args.output}")


if __name__ == "__main__":
    main()