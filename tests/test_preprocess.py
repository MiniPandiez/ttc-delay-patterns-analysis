import pytest

from src.preprocess import EmptyDatasetError, clean, load_raw
from src.schema import SchemaError, detect_columns, normalize_column_name

HEADER = "date,time,route,location,delay_minutes,incident_type\n"


def write_csv(tmp_path, body: str):
    path = tmp_path / "logs.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_normalize_column_name_handles_punctuation_and_spaces():
    assert normalize_column_name(" Delay (Minutes)! ") == "delay_minutes"


def test_detect_columns_requires_date_and_delay():
    with pytest.raises(SchemaError, match="date"):
        detect_columns(["route", "delay_minutes"])
    with pytest.raises(SchemaError, match="delay"):
        detect_columns(["date", "route"])


def test_clean_rejects_bad_rows_and_reports_each_reason(tmp_path):
    body = (
        "2023-01-02,08:15:00,501,Union Station,12,Signal Delay\n"
        "2023-01-02,09:00:00,501,Union Station,,Signal Delay\n"
        "not-a-date,10:00:00,504,King Station,5,Weather\n"
        "2023-01-03,17:30:00,504,Bloor-Yonge,-4,Crowding\n"
        "2023-01-03,18:00:00,504,King Station,5000,Crowding\n"
        "2023-01-04,07:45:00,,Bloor-Yonge,8,Crowding\n"
    )
    df, report = clean(load_raw(write_csv(tmp_path, body)))

    assert report.rows_in == 6
    assert report.rows_out == 2
    assert report.rejected == {
        "unparseable_timestamp": 1,
        "missing_delay": 1,
        "negative_delay": 1,
        "implausible_delay": 1,
    }
    assert report.missing_route == 1
    assert df["timestamp"].is_monotonic_increasing


def test_missing_delay_is_rejected_not_zero_filled(tmp_path):
    body = "2023-01-02,08:15:00,501,Union Station,,Signal Delay\n2023-01-02,09:00:00,501,Union Station,10,Signal Delay\n"
    df, _ = clean(load_raw(write_csv(tmp_path, body)))
    assert df["delay_minutes"].tolist() == [10.0]


def test_clean_raises_when_no_rows_are_valid(tmp_path):
    body = "not-a-date,10:00:00,504,King Station,5,Weather\n"
    with pytest.raises(EmptyDatasetError):
        clean(load_raw(write_csv(tmp_path, body)))