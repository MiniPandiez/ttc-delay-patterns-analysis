"""Command-line entry point for the TTC delay pipeline."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from src import EmptyDatasetError, SchemaError, run_pipeline

logger = logging.getLogger("ttc_delay")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze TTC delay patterns from raw delay logs.")
    parser.add_argument("--input", default="data/ttc_delay_logs.csv", help="Path to the delay CSV file.")
    parser.add_argument("--output-dir", default="results", help="Directory for charts and summary.json.")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = parser.parse_args(argv)

    logging.basicConfig(level=args.log_level, format="%(levelname)s %(message)s")

    input_path = Path(args.input)
    if not input_path.exists():
        logger.error("Dataset not found at '%s'. Generate one with: python data/generate_ttc_dataset.py", input_path)
        return 1

    try:
        result = run_pipeline(input_path, Path(args.output_dir))
    except (SchemaError, EmptyDatasetError) as exc:
        logger.error("%s", exc)
        return 1

    summary, quality = result["summary"], result["quality"]
    print("\nTTC Delay Analysis Summary")
    print("=" * 32)
    print(f"Rows kept:        {quality['rows_out']:,} of {quality['rows_in']:,}")
    for reason, count in quality["rejected"].items():
        print(f"  rejected {reason}: {count:,}")
    print(f"Average delay:    {summary['average_delay_minutes']:.2f} minutes")
    print(f"Median delay:     {summary['median_delay_minutes']:.2f} minutes")
    print(f"Peak delay hour:  {summary['peak_delay_hour']}:00 ({summary['peak_delay_hour_avg']:.2f} min avg)")
    route_delay = summary['top_route_delay']
    route_text = f"{route_delay:.2f} min avg" if route_delay is not None else "n/a"
    print(f"Most delayed route: {summary['top_route']} ({route_text})")
    print(f"Most reported location: {summary['top_location']} ({summary['top_location_count']:,} records)")
    print(f"\nCharts and summary.json saved to: {Path(args.output_dir).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())