import numpy as np
import pandas as pd
import pytest

from backend.analytics.risk import (
    calculate_historical_var,
    calculate_max_drawdown,
    calculate_risk_summary,
    calculate_sharpe_ratio,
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
            "daily_return": [
                np.nan, 0.10, -0.10, 0.10,
                np.nan, 0.05, -0.05, 0.05,
            ],
        }
    )


def test_calculate_sharpe_ratio(market_data):
    result = calculate_sharpe_ratio(market_data)

    assert result.shape == (2, 2)
    assert list(result["symbol"]) == ["AAPL", "SPY"]

    np.testing.assert_allclose(
        result["sharpe_ratio"],
        [np.sqrt(21), np.sqrt(21)],
        atol=1e-10,
    )


def test_sharpe_custom_risk_free_rate():
    data = pd.DataFrame(
        {
            "symbol": ["AAPL"] * 3,
            "daily_return": [-0.02, 0.0, 0.02],
        }
    )

    result = calculate_sharpe_ratio(
        data,
        risk_free_rate=0.1,
        trading_days=100,
    )

    assert result["sharpe_ratio"].iloc[0] == pytest.approx(-0.5)


def test_sharpe_zero_volatility():
    data = pd.DataFrame(
        {
            "symbol": ["AAPL"] * 3,
            "daily_return": [0.01, 0.01, 0.01],
        }
    )

    result = calculate_sharpe_ratio(data)

    assert pd.isna(result["sharpe_ratio"].iloc[0])


def test_calculate_max_drawdown(market_data):
    shuffled = market_data.sample(
        frac=1,
        random_state=42,
    )

    result = calculate_max_drawdown(shuffled)

    assert result.shape == (2, 2)

    np.testing.assert_allclose(
        result["max_drawdown"],
        [-0.10, -0.05],
        atol=1e-10,
    )


def test_calculate_historical_var(market_data):
    result = calculate_historical_var(market_data)

    assert result.shape == (2, 2)

    np.testing.assert_allclose(
        result["historical_var"],
        [0.08, 0.04],
        atol=1e-10,
    )


def test_historical_var_custom_confidence(market_data):
    result = calculate_historical_var(
        market_data,
        confidence_level=0.90,
    )

    np.testing.assert_allclose(
        result["historical_var"],
        [0.06, 0.03],
        atol=1e-10,
    )


def test_calculate_risk_summary(market_data):
    result = calculate_risk_summary(
        market_data,
        risk_free_rate=0.1,
        trading_days=100,
        confidence_level=0.90,
    )

    assert result.shape == (2, 4)

    assert list(result.columns) == [
        "symbol",
        "sharpe_ratio",
        "max_drawdown",
        "historical_var",
    ]

    assert list(result["symbol"]) == ["AAPL", "SPY"]

    expected_sharpe = [
        (0.10 / 3 - 0.001) / np.sqrt(0.04 / 3) * 10,
        (0.05 / 3 - 0.001) / np.sqrt(0.01 / 3) * 10,
    ]

    np.testing.assert_allclose(
        result["sharpe_ratio"],
        expected_sharpe,
        atol=1e-10,
    )

    np.testing.assert_allclose(
        result["max_drawdown"],
        [-0.10, -0.05],
        atol=1e-10,
    )

    np.testing.assert_allclose(
        result["historical_var"],
        [0.06, 0.03],
        atol=1e-10,
    )


def test_original_data_is_not_modified(market_data):
    original = market_data.copy(deep=True)

    calculate_sharpe_ratio(market_data)
    calculate_max_drawdown(market_data)
    calculate_historical_var(market_data)
    calculate_risk_summary(market_data)

    pd.testing.assert_frame_equal(
        market_data,
        original,
    )