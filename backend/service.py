
import pandas as pd

from backend.analytics.financial import (
    calculate_daily_returns,
    calculate_cumulative_returns,
    calculate_moving_averages,
    calculate_rolling_volatility,
    calculate_annualized_volatility,
    calculate_correlation_matrix,
    calculate_benchmark_comparison,
)

from backend.analytics.risk import (
    calculate_risk_summary,
)

from backend.analytics.anomalies import (
    detect_return_anomalies,
    detect_volume_anomalies,
    calculate_anomaly_summary,
)


def build_analytics(
    data: pd.DataFrame,
    benchmark: str = "SPY",
    risk_free_rate: float = 0.0,
    trading_days: int = 252,
    confidence_level: float = 0.95,
    anomaly_window: int = 20,
    anomaly_threshold: float = 3.0,
) -> dict[str, pd.DataFrame]:
    """Build financial, risk and anomaly analytics."""

    required_columns = {
        "date", "symbol", "open", "high",
        "low", "close", "volume",
    }

    missing_columns = required_columns - set(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if data.empty:
        raise ValueError("No market data available for analytics")

    analytics = data.copy()

    # financial analytics
    analytics = calculate_daily_returns(analytics)
    analytics = calculate_cumulative_returns(analytics)
    analytics = calculate_moving_averages(analytics)
    analytics = calculate_rolling_volatility(analytics)
    analytics = calculate_annualized_volatility(
        analytics,
        trading_days=trading_days,
    )

    # risk analytics
    risk_summary = calculate_risk_summary(
        analytics,
        risk_free_rate=risk_free_rate,
        trading_days=trading_days,
        confidence_level=confidence_level,
    )

    correlation_matrix = calculate_correlation_matrix(
        analytics
    )

    # anomaly detection
    analytics = detect_return_anomalies(
        analytics,
        window=anomaly_window,
        threshold=anomaly_threshold,
    )

    analytics = detect_volume_anomalies(
        analytics,
        window=anomaly_window,
        threshold=anomaly_threshold,
    )

    anomaly_summary = calculate_anomaly_summary(
        analytics
    )

    # benchmark comparison
    analytics = calculate_benchmark_comparison(
        analytics,
        benchmark=benchmark,
    )

    return {
        "market_data": analytics,
        "risk_summary": risk_summary,
        "correlation_matrix": correlation_matrix,
        "anomaly_summary": anomaly_summary,
    }
