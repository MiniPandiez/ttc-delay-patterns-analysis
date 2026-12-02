from src.analysis import compute_time_series_metrics, summarize_delay_patterns
from src.preprocess import clean, load_raw

HEADER = "date,time,route,location,delay_minutes,incident_type\n"


def build(tmp_path, body):
    path = tmp_path / "logs.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    df, _ = clean(load_raw(path))
    return df


def test_summary_finds_peak_hour_route_and_location(tmp_path):
    df = build(
        tmp_path,
        "2023-01-02,08:00:00,501,Union Station,30,Signal Delay\n"
        "2023-01-02,08:10:00,501,Union Station,20,Signal Delay\n"
        "2023-01-02,12:00:00,504,King Station,4,Weather\n"
        "2023-01-03,12:30:00,504,Union Station,6,Weather\n",
    )
    summary = summarize_delay_patterns(df)

    assert summary["peak_delay_hour"] == 8
    assert summary["top_route"] == "501"
    assert summary["top_location"] == "Union Station"
    assert summary["top_location_count"] == 3


def test_missing_routes_are_skipped_not_reported_as_a_route(tmp_path):
    df = build(tmp_path, "2023-01-02,08:00:00,,Union Station,30,Signal Delay\n")
    summary = summarize_delay_patterns(df)

    assert summary["top_route"] is None
    metrics = compute_time_series_metrics(df)
    assert metrics["route_delay"].empty