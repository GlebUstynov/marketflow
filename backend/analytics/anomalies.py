import numpy as np
import pandas as pd

def detect_return_anomalies(
    data: pd.DataFrame,
    window: int = 20,
    threshold: float = 3.0
) -> pd.DataFrame:

    if not isinstance(window, (int, np.integer)) or window < 2:
        raise ValueError("Window must be an integer of at least 2")

    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError("Threshold must be finite and positive")
    
    df_copy = data.copy()
    df_copy = df_copy.sort_values(["symbol", "date"])
    df_copy["return_rolling_mean"] = (
        df_copy.groupby("symbol")["daily_return"]
        .transform(lambda x: x.shift(1).rolling(window=window).mean()))
    df_copy["return_rolling_std"] = (
            df_copy.groupby("symbol")["daily_return"]
            .transform(lambda x: x.shift(1).rolling(window=window).std()))
    df_copy["return_rolling_std"] = df_copy["return_rolling_std"].replace(0, np.nan)

    df_copy["return_zscore"] = ((df_copy["daily_return"] - df_copy["return_rolling_mean"])
                                 / df_copy["return_rolling_std"])
    df_copy["is_return_anomaly"] = df_copy["return_zscore"].abs() >= threshold

    return df_copy


def detect_volume_anomalies(
    data: pd.DataFrame,
    window: int = 20,
    threshold: float = 3.0
) -> pd.DataFrame:

    if not isinstance(window, (int, np.integer)) or window < 2:
        raise ValueError("Window must be an integer of at least 2")

    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError("Threshold must be finite and positive")

    
    df_copy = data.copy()
    df_copy = df_copy.sort_values(["symbol", "date"])

    df_copy["volume_rolling_mean"] = (
        df_copy.groupby("symbol")["volume"]
        .transform(lambda x: x.shift(1).rolling(window=window).mean())
    )

    df_copy["volume_rolling_std"] = (
            df_copy.groupby("symbol")["volume"]
            .transform(lambda x: x.shift(1).rolling(window=window).std())
        )
    df_copy["volume_rolling_std"] = df_copy["volume_rolling_std"].replace(0, np.nan)

    df_copy["volume_zscore"] = (
        (df_copy["volume"] - df_copy["volume_rolling_mean"])
        / df_copy["volume_rolling_std"])

    df_copy["is_volume_anomaly"] = (
        df_copy["volume_zscore"].abs() >= threshold)

    return df_copy


def calculate_anomaly_summary(
    data: pd.DataFrame
) -> pd.DataFrame:

    summary = data.groupby("symbol").agg(
        total_records = ("symbol", "size"),
        return_anomalies = ("is_return_anomaly", "sum"),
        volume_anomalies = ("is_volume_anomaly", "sum"),
        valid_return_records = ("return_zscore", "count"),
        valid_volume_records = ("volume_zscore", "count"),
    ).reset_index()

    summary["return_anomaly_rate"] = (
    summary["return_anomalies"]
    / summary["valid_return_records"].replace(0, np.nan)
    )

    summary["volume_anomaly_rate"] = (
        summary["volume_anomalies"]
        / summary["valid_volume_records"].replace(0, np.nan)
        )

    return summary