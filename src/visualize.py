"""Chart generation for the TTC delay analysis."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

from .analysis import compute_time_series_metrics  # noqa: E402

logger = logging.getLogger(__name__)

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TOP_N = 10

sns.set_theme(style="whitegrid")

# Matplotlib logs INFO messages whenever route labels look numeric; they are harmless.
logging.getLogger("matplotlib.category").setLevel(logging.WARNING)


def _save(path: Path) -> Path:
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()
    return path


def _plot_hourly(hourly: pd.DataFrame, path: Path) -> Path:
    plt.figure(figsize=(10, 6))
    plt.plot(hourly["hour"], hourly["avg_delay_minutes"], color="#1f77b4", marker="o", linewidth=2)
    plt.title("Average Delay by Hour of Day")
    plt.xlabel("Hour")
    plt.ylabel("Average Delay (minutes)")
    plt.xticks(range(0, 24))
    plt.grid(alpha=0.35)
    return _save(path)


def _plot_daily(daily: pd.DataFrame, path: Path) -> Path:
    ordered = daily.set_index("day_of_week").reindex(DAY_ORDER).dropna().reset_index()
    plt.figure(figsize=(10, 6))
    sns.barplot(data=ordered, x="day_of_week", y="avg_delay_minutes", color="#4C72B0", order=DAY_ORDER)
    plt.title("Average Delay by Day of Week")
    plt.xlabel("Day of Week")
    plt.ylabel("Average Delay (minutes)")
    plt.xticks(rotation=20)
    return _save(path)


def _plot_ranked(stats: pd.DataFrame, label: str, title: str, color: str, path: Path) -> Path:
    top = stats.head(TOP_N)
    plt.figure(figsize=(10, 6))
    sns.barplot(data=top, y=label, x="avg_delay_minutes", color=color, orient="h")
    plt.title(title)
    plt.xlabel("Average Delay (minutes)")
    plt.ylabel(label.capitalize())
    plt.gca().invert_yaxis()
    return _save(path)


def generate_visualizations(df: pd.DataFrame, output_dir: str | Path) -> list[Path]:
    """Write the four delay charts to output_dir and return their paths."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    metrics = compute_time_series_metrics(df)
    return [
        _plot_hourly(metrics["hourly_delay"], output_path / "average_delay_by_hour.png"),
        _plot_daily(metrics["daily_delay"], output_path / "delay_by_day_of_week.png"),
        _plot_ranked(
            metrics["route_delay"], "route", "Top Routes by Average Delay", "#DD8452",
            output_path / "top_routes_by_delay.png",
        ),
        _plot_ranked(
            metrics["location_delay"], "location", "Top Locations by Average Delay", "#55A868",
            output_path / "top_locations_by_delay.png",
        ),
    ]