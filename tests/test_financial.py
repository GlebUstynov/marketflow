import numpy as np
import pandas as pd
import pytest

from backend.analytics.financial import (
    calculate_annualized_volatility,
    calculate_benchmark_comparison,
    calculate_correlation_matrix,
    calculate_cumulative_returns,
    calculate_daily_returns,
    calculate_moving_averages,
    calculate_rolling_volatility,
)


@pytest.fixture
def market_data():
    return pd.DataFrame(
        {
            "date": pd.to_datetime(
                [
                    "2026-01-05",
                    "2026-01-06",
                    "2026-01-07",
                    "2026-01-08",
                ] * 2
            ).date,
            "symbol": ["AAPL"] * 4 + ["SPY"] * 4,
            "close": [
                100.0, 110.0, 99.0, 108.9,
                100.0, 105.0, 99.75, 104.7375,
            ],
        }
    )


def test_calculate_daily_returns(market_data):
    result = calculate_daily_returns(market_data)

    expected = [
        np.nan, 0.10, -0.10, 0.10,
        np.nan, 0.05, -0.05, 0.05,
    ]

    np.testing.assert_allclose(
        result["daily_return"],
        expected,
        atol=1e-10,
        equal_nan=True,
    )

    assert len(result) == len(market_data)


def test_calculate_cumulative_returns(market_data):
    data = calculate_daily_returns(market_data)
    result = calculate_cumulative_returns(data)

    expected = [
        0.0, 0.10, -0.01, 0.089,
        0.0, 0.05, -0.0025, 0.047375,
    ]

    np.testing.assert_allclose(
        result["cumulative_return"],
        expected,
        atol=1e-10,
    )


def test_calculate_moving_averages(market_data):
    result = calculate_moving_averages(
        market_data,
        windows=(2, 3),
    )

    expected_sma_2 = [
        np.nan, 105.0, 104.5, 103.95,
        np.nan, 102.5, 102.375, 102.24375,
    ]

    np.testing.assert_allclose(
        result["sma_2"],
        expected_sma_2,
        atol=1e-10,
        equal_nan=True,
    )

    assert "sma_3" in result.columns
    assert result["sma_3"].isna().sum() == 4


def test_calculate_rolling_volatility(market_data):
    data = calculate_daily_returns(market_data)
    result = calculate_rolling_volatility(data, window=2)

    expected = [
        np.nan, np.nan, np.sqrt(0.02), np.sqrt(0.02),
        np.nan, np.nan, np.sqrt(0.005), np.sqrt(0.005),
    ]

    np.testing.assert_allclose(
        result["rolling_volatility"],
        expected,
        atol=1e-10,
        equal_nan=True,
    )


def test_calculate_annualized_volatility(market_data):
    data = calculate_daily_returns(market_data)
    data = calculate_rolling_volatility(data, window=2)

    result = calculate_annualized_volatility(data)

    expected = [
        np.nan, np.nan, np.sqrt(5.04), np.sqrt(5.04),
        np.nan, np.nan, np.sqrt(1.26), np.sqrt(1.26),
    ]

    np.testing.assert_allclose(
        result["annualized_volatility"],
        expected,
        atol=1e-10,
        equal_nan=True,
    )


def test_calculate_correlation_matrix(market_data):
    data = calculate_daily_returns(market_data)
    result = calculate_correlation_matrix(data)

    assert result.shape == (2, 2)
    assert list(result.columns) == ["AAPL", "SPY"]
    assert list(result.index) == ["AAPL", "SPY"]

    np.testing.assert_allclose(
        result.to_numpy(),
        np.ones((2, 2)),
        atol=1e-10,
    )


def test_calculate_benchmark_comparison(market_data):
    data = calculate_daily_returns(market_data)
    result = calculate_benchmark_comparison(data)

    expected = [
        np.nan, 0.05, -0.05, 0.05,
        np.nan, 0.0, 0.0, 0.0,
    ]

    np.testing.assert_allclose(
        result["excess_return"],
        expected,
        atol=1e-10,
        equal_nan=True,
    )

    assert len(result) == len(data)


def test_benchmark_missing_date(market_data):
    market_data = market_data.drop(index=7)

    data = calculate_daily_returns(market_data)
    result = calculate_benchmark_comparison(data)

    assert len(result) == len(data)

    aapl = result[result["symbol"] == "AAPL"]

    assert pd.isna(aapl["benchmark_return"].iloc[-1])
    assert pd.isna(aapl["excess_return"].iloc[-1])


def test_original_data_is_not_modified(market_data):
    original = market_data.copy(deep=True)

    result = calculate_daily_returns(market_data)
    result = calculate_cumulative_returns(result)
    result = calculate_moving_averages(result)
    result = calculate_rolling_volatility(result, window=2)
    result = calculate_annualized_volatility(result)

    calculate_correlation_matrix(result)
    calculate_benchmark_comparison(result)

    pd.testing.assert_frame_equal(market_data, original)