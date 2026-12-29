
import numpy as np
import pandas as pd
import pytest

from unittest.mock import patch
from sqlalchemy.exc import SQLAlchemyError

from backend.analytics.financial import (
    calculate_cumulative_returns,
    calculate_annualized_volatility,
)
from backend.analytics.risk import (
    calculate_sharpe_ratio,
    calculate_historical_var,
)
from backend.analytics.anomalies import (
    detect_return_anomalies,
    detect_volume_anomalies,
)
from backend.processing.normalization import (
    validate_market_data_with_report,
)
from backend.pipeline import MarketDataPipeline


@pytest.mark.parametrize(
    "function",
    [detect_return_anomalies, detect_volume_anomalies],
)
def test_invalid_anomaly_window(function):
    with pytest.raises(ValueError):
        function(pd.DataFrame(), window=0)


@pytest.mark.parametrize(
    "function",
    [detect_return_anomalies, detect_volume_anomalies],
)
def test_invalid_anomaly_threshold(function):
    with pytest.raises(ValueError):
        function(pd.DataFrame(), threshold=-3)


def test_invalid_trading_days_volatility():
    with pytest.raises(ValueError):
        calculate_annualized_volatility(
            pd.DataFrame(), trading_days=0
        )


def test_invalid_trading_days_sharpe():
    with pytest.raises(ValueError):
        calculate_sharpe_ratio(
            pd.DataFrame(), trading_days=0
        )


def test_invalid_risk_free_rate():
    with pytest.raises(ValueError):
        calculate_sharpe_ratio(
            pd.DataFrame(), risk_free_rate=np.inf
        )


@pytest.mark.parametrize("confidence", [0, 1, -0.5])
def test_invalid_var_confidence(confidence):
    with pytest.raises(ValueError):
        calculate_historical_var(
            pd.DataFrame(), confidence_level=confidence
        )


def test_cumulative_returns_unsorted():
    data = pd.DataFrame({
        "symbol": ["AAPL", "AAPL", "AAPL"],
        "date": pd.to_datetime([
            "2026-12-03",
            "2026-12-01",
            "2026-12-02",
        ]),
        "daily_return": [0.20, np.nan, 0.10],
    })

    result = calculate_cumulative_returns(data)

    assert result["date"].is_monotonic_increasing

    np.testing.assert_allclose(
        result["cumulative_return"],
        [0.0, 0.10, 0.32],
    )


def test_normalization_infinite_values():
    data = pd.DataFrame({
        "date": pd.to_datetime([
            "2026-12-01",
            "2026-12-02",
        ]),
        "symbol": ["AAPL", "AAPL"],
        "open": [100.0, 100.0],
        "high": [110.0, np.inf],
        "low": [90.0, 90.0],
        "close": [105.0, 105.0],
        "volume": [1000, 1000],
    })

    result, report = validate_market_data_with_report(data)

    assert len(result) == 1
    assert report["invalid_ohlcv"] == 1
    assert report["valid_records"] == 1


def test_pipeline_symbol_normalization():
    pipeline = MarketDataPipeline(
        [" aapl ", "AAPL", "nvda"]
    )

    assert pipeline.symbols == ["AAPL", "NVDA"]


def test_csv_fallback_filters_symbols():
    cached_data = pd.DataFrame({
        "symbol": ["AAPL", "NVDA", "SPY"],
    })

    pipeline = MarketDataPipeline(["AAPL"])

    with (
        patch(
            "backend.pipeline.load_market_data",
            side_effect=SQLAlchemyError("Unavailable"),
        ),
        patch(
            "backend.pipeline.load_processed_data",
            return_value=cached_data,
        ),
    ):
        result = pipeline.load_cached_data()

    assert result["symbol"].tolist() == ["AAPL"]


def test_postgres_cache_filters_symbols():
    cached_data = pd.DataFrame({
        "symbol": ["AAPL", "NVDA", "SPY"],
    })

    pipeline = MarketDataPipeline(["AAPL"])

    with (
        patch(
            "backend.pipeline.load_market_data",
            return_value=cached_data,
        ),
        patch(
            "backend.pipeline.load_processed_data"
        ) as mock_csv,
    ):
        result = pipeline.load_cached_data()

    assert result["symbol"].tolist() == ["AAPL"]
    mock_csv.assert_not_called()
