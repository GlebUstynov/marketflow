import numpy as np
import pandas as pd



def calculate_sharpe_ratio(
    data: pd.DataFrame,
    risk_free_rate: float = 0.0,
    trading_days: int = 252
) -> pd.DataFrame:

    if not np.isfinite(trading_days) or trading_days <= 0:
        raise ValueError("Trading days must be finite and positive")

    if not np.isfinite(risk_free_rate):
        raise ValueError("Risk-free rate must be finite")
    
    df_copy = data.copy()
    stats = df_copy.groupby("symbol")["daily_return"].agg(["mean", "std"])
    daily_risk_free_rate = risk_free_rate / trading_days
    stats["std"] = stats["std"].replace(0, np.nan)

    stats["sharpe_ratio"] = (
        (stats["mean"] - daily_risk_free_rate)
        / stats["std"]
        * np.sqrt(trading_days)
    )
    stats = stats.reset_index()
    return stats[["symbol", "sharpe_ratio"]]


def calculate_max_drawdown(
    data: pd.DataFrame
) -> pd.DataFrame:
    df_copy = data.copy()
    df_copy = df_copy.sort_values(["symbol", "date"])
    df_copy["running_peak"] = df_copy.groupby("symbol")["close"].cummax()
    df_copy["drawdown"] = (
        (df_copy["close"] - df_copy["running_peak"])
        /df_copy["running_peak"])
    min_drawdown = df_copy.groupby("symbol")["drawdown"].min()
    return min_drawdown.reset_index(name="max_drawdown")


def calculate_historical_var(
    data: pd.DataFrame,
    confidence_level: float = 0.95
) -> pd.DataFrame:

    if not 0 < confidence_level < 1:
        raise ValueError("Confidence level must be between 0 and 1")

    df_copy = data.copy()
    quantile_level = 1 - confidence_level
    historical_var = df_copy.groupby("symbol")["daily_return"].quantile(quantile_level)
    historical_var = -historical_var
    return historical_var.reset_index(name="historical_var")



def calculate_risk_summary(
    data: pd.DataFrame,
    risk_free_rate: float = 0.0,
    trading_days: int = 252,
    confidence_level: float = 0.95
) -> pd.DataFrame:
    sharpe = calculate_sharpe_ratio(data=data, risk_free_rate=risk_free_rate, trading_days=trading_days)
    drawdown = calculate_max_drawdown(data=data)
    historical_var = calculate_historical_var(data=data, confidence_level=confidence_level, )
    merged_sharp_drawdown = sharpe.merge(
        drawdown,
        on="symbol",
        how="left"
    )
    final_merged_table = merged_sharp_drawdown.merge(
        historical_var,
        on="symbol",
        how="left"
    )
    return final_merged_table

