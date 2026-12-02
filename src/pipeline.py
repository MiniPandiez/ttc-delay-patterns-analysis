"""End-to-end pipeline: load, validate, analyze, and write outputs."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .analysis import summarize_delay_patterns
from .preprocess import clean, load_raw
from .visualize import generate_visualizations

logger = logging.getLogger(__name__)


def run_pipeline(input_path: str | Path, output_dir: str | Path) -> dict:
    """Run every stage and write summary.json plus the charts to output_dir."""
    output_path = Path(output_dir)

    raw = load_raw(input_path)
    df, report = clean(raw)
    logger.info("Kept %d of %d rows (%d rejected)", report.rows_out, report.rows_in, report.rows_rejected)

    summary = summarize_delay_patterns(df)
    generate_visualizations(df, output_path)

    result = {"summary": summary, "quality": report.to_dict()}
    output_path.mkdir(parents=True, exist_ok=True)
    (output_path / "summary.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    return result