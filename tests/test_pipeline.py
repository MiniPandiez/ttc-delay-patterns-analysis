from data.generate_ttc_dataset import generate_ttc_delay_dataset
from src.pipeline import run_pipeline

OUTPUTS = [
    "average_delay_by_hour.png",
    "delay_by_day_of_week.png",
    "top_routes_by_delay.png",
    "top_locations_by_delay.png",
    "summary.json",
]


def test_pipeline_writes_charts_and_summary(tmp_path):
    data_path = tmp_path / "logs.csv"
    generate_ttc_delay_dataset(data_path, n_rows=2000, seed=7)
    output_dir = tmp_path / "results"

    result = run_pipeline(data_path, output_dir)

    for name in OUTPUTS:
        assert (output_dir / name).exists(), name
    assert result["summary"]["total_records"] == 2000
    assert result["quality"]["rows_rejected"] == 0