import numpy as np
import pandas as pd
import pytest

from backend.analytics.anomalies import (
    detect_return_anomalies,
    detect_volume_anomalies,
    calculate_anomaly_summary,
)


@pytest.fixture
def sample_data():
    return pd.DataFrame({
        "symbol": ["AAPL"] * 6,
        "date": pd.date_range("2024-01-01", periods=6),
        "daily_return": [0.01, 0.02, 0.01, 0.02, 0.15, 0.01],
        "volume": [100, 110, 100, 110, 500, 100],
    })


def test_detect_return_anomalies(sample_data):
    result = detect_return_anomalies(
        sample_data, window=4, threshold=3.0
    )

    assert result["is_return_anomaly"].sum() == 1
    assert bool(result.iloc[4]["is_return_anomaly"])
    assert not bool(result.iloc[5]["is_return_anomaly"])


def test_detect_volume_anomalies(sample_data):
    result = detect_volume_anomalies(
        sample_data, window=4, threshold=3.0
    )

    assert result["is_volume_anomaly"].sum() == 1
    assert bool(result.iloc[4]["is_volume_anomaly"])
    assert not bool(result.iloc[5]["is_volume_anomaly"])


def test_no_look_ahead_bias(sample_data):
    result = detect_return_anomalies(sample_data, window=4)

    assert result.iloc[4]["return_rolling_mean"] == pytest.approx(
        0.015
    )

    expected_std = np.std(
        [0.01, 0.02, 0.01, 0.02], ddof=1
    )

    expected_zscore = (0.15 - 0.015) / expected_std

    assert result.iloc[4]["return_zscore"] == pytest.approx(
        expected_zscore
    )

    volume_result = detect_volume_anomalies(
        sample_data, window=4
    )

    assert volume_result.iloc[4]["volume_rolling_mean"] == 105


def test_independent_symbols(sample_data):
    second_asset = sample_data.copy()
    second_asset["symbol"] = "NVDA"
    second_asset["volume"] *= 10

    data = pd.concat(
        [sample_data, second_asset], ignore_index=True
    )

    result = detect_volume_anomalies(data, window=4)

    for _, group in result.groupby("symbol"):
        assert group["volume_zscore"].iloc[:4].isna().all()
        assert group["is_volume_anomaly"].sum() == 1

    means = result.groupby("symbol")["volume_rolling_mean"]

    assert means.get_group("AAPL").iloc[4] == 105
    assert means.get_group("NVDA").iloc[4] == 1050


def test_insufficient_observations(sample_data):
    result = detect_return_anomalies(sample_data, window=20)

    assert result["return_zscore"].isna().all()
    assert not result["is_return_anomaly"].any()

    result = detect_volume_anomalies(sample_data, window=20)

    assert result["volume_zscore"].isna().all()
    assert not result["is_volume_anomaly"].any()


def test_zero_standard_deviation(sample_data):
    data = sample_data.copy()
    data["daily_return"] = 0.01
    data["volume"] = 100

    result = detect_return_anomalies(data, window=4)
    result = detect_volume_anomalies(result, window=4)

    assert result["return_zscore"].isna().all()
    assert result["volume_zscore"].isna().all()
    assert not result["is_return_anomaly"].any()
    assert not result["is_volume_anomaly"].any()


def test_anomaly_summary(sample_data):
    result = detect_return_anomalies(sample_data, window=4)
    result = detect_volume_anomalies(result, window=4)

    summary = calculate_anomaly_summary(result)
    row = summary.iloc[0]

    assert len(summary) == 1
    assert row["symbol"] == "AAPL"
    assert row["total_records"] == 6
    assert row["return_anomalies"] == 1
    assert row["volume_anomalies"] == 1
    assert row["valid_return_records"] == 2
    assert row["valid_volume_records"] == 2
    assert row["return_anomaly_rate"] == pytest.approx(0.5)
    assert row["volume_anomaly_rate"] == pytest.approx(0.5)


def test_summary_without_valid_records(sample_data):
    result = detect_return_anomalies(sample_data, window=20)
    result = detect_volume_anomalies(result, window=20)

    summary = calculate_anomaly_summary(result)
    row = summary.iloc[0]

    assert row["valid_return_records"] == 0
    assert row["valid_volume_records"] == 0
    assert row["return_anomalies"] == 0
    assert row["volume_anomalies"] == 0
    assert pd.isna(row["return_anomaly_rate"])
    assert pd.isna(row["volume_anomaly_rate"])


def test_original_dataframe_unchanged(sample_data):
    original = sample_data.copy(deep=True)

    detect_return_anomalies(sample_data, window=4)
    detect_volume_anomalies(sample_data, window=4)

    pd.testing.assert_frame_equal(sample_data, original)

    result = detect_return_anomalies(sample_data, window=4)
    result = detect_volume_anomalies(result, window=4)
    original_result = result.copy(deep=True)

    calculate_anomaly_summary(result)

    pd.testing.assert_frame_equal(result, original_result)