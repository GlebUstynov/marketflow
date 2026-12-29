import pandas as pd
import numpy as np


def calculate_daily_returns(
    data: pd.DataFrame
) -> pd.DataFrame:
    df_copy = data.copy()
    df_copy = df_copy.sort_values(by=["symbol", "date"])

    df_copy["daily_return"] = (df_copy.groupby("symbol")["close"].pct_change(fill_method=None))

    return df_copy


def calculate_cumulative_returns(
    data: pd.DataFrame
) -> pd.DataFrame:
    df_copy = data.copy()
    df_copy = df_copy.sort_values(["symbol", "date"])

    series_daily = pd.Series(df_copy["daily_return"])
    series_daily = series_daily.fillna(0)
    daily_res = series_daily + 1
    daily_res = daily_res.groupby(df_copy["symbol"])

    df_copy["cumulative_return"] = daily_res.cumprod() - 1

    return df_copy


def calculate_moving_averages(
    data: pd.DataFrame,
    windows: tuple[int, ...] = (20, 50, 200)
) -> pd.DataFrame:
    df_copy = data.copy()
    df_copy = df_copy.sort_values(by=["symbol", "date"])
    for window in windows:
        df_copy[f"sma_{window}"] = df_copy.groupby("symbol")["close"].transform(lambda x: x.rolling(window=window).mean())

    return df_copy 


def calculate_rolling_volatility(
    data: pd.DataFrame,
    window: int=20
) -> pd.DataFrame:
    df_copy = data.copy()
    df_copy = df_copy.sort_values(["symbol", "date"])
    df_copy["rolling_volatility"] = (
        df_copy.groupby("symbol")["daily_return"]
        .transform(lambda x: x.rolling(window=window).std())
        )

    return df_copy


def calculate_annualized_volatility(
    data: pd.DataFrame,
    trading_days: int = 252
) -> pd.DataFrame:
    if not np.isfinite(trading_days) or trading_days <= 0:
        raise ValueError("Trading days must be finite and positive")

    df_copy = data.copy()

    df_copy["annualized_volatility"] = (
        df_copy["rolling_volatility"] * np.sqrt(trading_days)
    )

    return df_copy


def calculate_correlation_matrix(
    data: pd.DataFrame
) -> pd.DataFrame:
    df_copy = data.copy()
    df_copy = df_copy.pivot(
        index="date",
        columns="symbol",
        values="daily_return"
    )
    return df_copy.corr()


def calculate_benchmark_comparison(
        data: pd.DataFrame,
        benchmark: str = "SPY"
) -> pd.DataFrame:
    df_copy = data.copy()
    benchmark_data = df_copy[df_copy["symbol"] == benchmark]
    benchmark_data = benchmark_data[["date", "daily_return"]]
    benchmark_data = benchmark_data.rename(
        columns={"daily_return" : "benchmark_return"}
    )
    final_df = df_copy.merge(
        benchmark_data,
        on="date",
        how="left"
    )
    final_df["excess_return"] = final_df["daily_return"] - final_df["benchmark_return"] 

    return final_df