import pandas as pd
import pytest

from backend.service import build_analytics


@pytest.fixture
def market_data():
    rows = []

    for symbol, base_price in [("AAPL", 100), ("SPY", 200)]:
        for i, date in enumerate(
            pd.date_range("2025-01-01", periods=30, freq="B")
        ):
            close = base_price + i + i % 3

            rows.append(
                {
                    "date": date,
                    "symbol": symbol,
                    "open": close - 1,
                    "high": close + 2,
                    "low": close - 2,
                    "close": close,
                    "volume": 1000 + i * 10,
                }
            )

    return pd.DataFrame(rows)


def test_build_analytics(market_data):
    original = market_data.copy(deep=True)

    result = build_analytics(market_data)

    assert set(result) == {
        "market_data",
        "risk_summary",
        "correlation_matrix",
        "anomaly_summary",
    }

    analytics = result["market_data"]

    assert len(analytics) == len(market_data)

    expected_columns = {
        "daily_return",
        "cumulative_return",
        "sma_20",
        "sma_50",
        "sma_200",
        "rolling_volatility",
        "annualized_volatility",
        "benchmark_return",
        "excess_return",
        "return_zscore",
        "volume_zscore",
        "is_return_anomaly",
        "is_volume_anomaly",
    }

    assert expected_columns.issubset(analytics.columns)

    assert result["risk_summary"].shape == (2, 4)
    assert result["correlation_matrix"].shape == (2, 2)
    assert result["anomaly_summary"].shape == (2, 8)

    spy = analytics[analytics["symbol"] == "SPY"]
    excess_returns = spy["excess_return"].dropna()

    assert not excess_returns.empty
    assert (excess_returns.abs() < 1e-10).all()

    pd.testing.assert_frame_equal(
        market_data, original
    )


def test_build_analytics_empty_data(market_data):
    empty_data = market_data.iloc[:0]

    with pytest.raises(
        ValueError,
        match="No market data available",
    ):
        build_analytics(empty_data)


def test_build_analytics_missing_columns(market_data):
    invalid_data = market_data.drop(columns=["close"])

    with pytest.raises(
        ValueError,
        match="Missing required columns",
    ):
        build_analytics(invalid_data)