import pandas as pd 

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


def validate_market_data(
        data:pd.DataFrame
) -> pd.DataFrame:
    validated_data=data.copy()
    
    validated_data=validated_data.dropna(subset=REQUIRED_COLUMNS)

    validated_data=validated_data[
        (validated_data["open"]>0) & (validated_data["high"]>0) & (validated_data["low"]>0) 
        & (validated_data["close"]>0) & (validated_data["volume"]>=0)
        & (validated_data["high"]>=validated_data["open"])
        & (validated_data["high"]>=validated_data["close"])
        & (validated_data["high"]>= validated_data["low"])
        & (validated_data["low"]<=validated_data["open"])
        & (validated_data["low"]<=validated_data["close"])
    ]

    validated_data=validated_data.drop_duplicates(
        subset=["date", "symbol"],
        keep="last"
    )
    validated_data=validated_data.sort_values(by=["symbol", "date"] )
    validated_data=validated_data.reset_index(drop=True)

    return validated_data

def process_market_data(
        market_data: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    datasets=[]

    for symbol, df in market_data.items():
        normalized_df=normalize_market_data(df, symbol)
        datasets.append(normalized_df)

    if not datasets:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)

    combined_df=pd.concat(datasets, ignore_index=True)
    validated_df=validate_market_data(combined_df)
    return validated_df
