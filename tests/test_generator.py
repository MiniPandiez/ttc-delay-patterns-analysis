import pandas as pd

from data.generate_ttc_dataset import generate_ttc_delay_dataset
from src.preprocess import clean, load_raw

PEAK_HOURS = [6, 7, 8, 9, 15, 16, 17, 18]


def test_generator_is_reproducible_for_a_seed(tmp_path):
    a = generate_ttc_delay_dataset(tmp_path / "a.csv", n_rows=300, seed=1)
    b = generate_ttc_delay_dataset(tmp_path / "b.csv", n_rows=300, seed=1)
    pd.testing.assert_frame_equal(a, b)


def test_peak_hours_have_longer_average_delays(tmp_path):
    df = generate_ttc_delay_dataset(tmp_path / "logs.csv", n_rows=20000, seed=5)
    hour = df["time"].str[:2].astype(int)
    is_peak = hour.isin(PEAK_HOURS)
    assert df.loc[is_peak, "delay_minutes"].mean() > df.loc[~is_peak, "delay_minutes"].mean() * 1.2


def test_generator_output_passes_validation(tmp_path):
    path = tmp_path / "logs.csv"
    generate_ttc_delay_dataset(path, n_rows=500, seed=3)
    _, report = clean(load_raw(path))

    assert report.rows_out == 500
    assert report.rejected == {}