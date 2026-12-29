import pandas as pd 
import numpy as np

REQUIRED_COLUMNS=["date", "symbol", "open", "high", "low", "close", "volume"]

def normalize_market_data(
    data: pd.DataFrame,
    symbol:str
) -> pd.DataFrame:
    normalized_data=data.copy()
    normalized_data["symbol"]=symbol.upper()
    normalized_data=normalized_data.reset_index()
    normalized_data.columns=normalized_data.columns.str.lower()

    normalized_data["date"]=normalized_data["date"].dt.tz_localize(None)
    normalized_data["date"]=normalized_data["date"].dt.date

    normalized_data=normalized_data[REQUIRED_COLUMNS]
    return normalized_data


def validate_market_data_with_report(
        data:pd.DataFrame
) -> tuple[pd.DataFrame, dict[str, int | float]]:
    validated_data=data.copy()
    total_records = len(validated_data)

    validated_data = validated_data.dropna(subset=REQUIRED_COLUMNS)

    missing_values = total_records - len(validated_data)

    before_ohlcv = len(validated_data)

    numeric_columns = ["open", "high", "low", "close", "volume"]

    if not validated_data.empty:
        validated_data = validated_data[
        np.isfinite(validated_data[numeric_columns]).all(axis=1)
    ]

    validated_data=validated_data[
        (validated_data["open"]>0) & (validated_data["high"]>0) & (validated_data["low"]>0) 
        & (validated_data["close"]>0) & (validated_data["volume"]>=0)
        & (validated_data["high"]>=validated_data["open"])
        & (validated_data["high"]>=validated_data["close"])
        & (validated_data["high"]>= validated_data["low"])
        & (validated_data["low"]<=validated_data["open"])
        & (validated_data["low"]<=validated_data["close"])
    ]

    invalid_ohlcv = before_ohlcv - len(validated_data)

    before_duplicates = len(validated_data)

    validated_data=validated_data.drop_duplicates(
        subset=["date", "symbol"],
        keep="last"
    )

    duplicate_records = before_duplicates - len(validated_data)

    validated_data=validated_data.sort_values(by=["symbol", "date"] )
    validated_data=validated_data.reset_index(drop=True)

    valid_records = len(validated_data)
    rejected_records = total_records - valid_records

    quality_score = (
    valid_records / total_records * 100
    if total_records > 0 else 0.0
    )

    report = {
        "total_records": total_records,
        "missing_values": missing_values,
        "invalid_ohlcv": invalid_ohlcv,
        "duplicate_records": duplicate_records,
        "valid_records": valid_records,
        "rejected_records": rejected_records,
        "quality_score": quality_score
    }

    return validated_data, report

def validate_market_data(data: pd.DataFrame) -> pd.DataFrame:
    validated_data, _ = validate_market_data_with_report(data)
    return validated_data

def process_market_data_with_report(
    market_data: dict[str, pd.DataFrame]
) -> tuple[pd.DataFrame, dict[str, int | float]]:
    datasets = []

    for symbol, df in market_data.items():
        normalized_df = normalize_market_data(df, symbol)
        datasets.append(normalized_df)

    if not datasets:
        combined_df = pd.DataFrame(columns=REQUIRED_COLUMNS)
    else:
        combined_df = pd.concat(datasets, ignore_index=True)

    return validate_market_data_with_report(combined_df)


def process_market_data(
    market_data: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    validated_data, _ = process_market_data_with_report(market_data)
    return validated_data