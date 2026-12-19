import pandas as pd

from sqlalchemy.exc import SQLAlchemyError

from backend.database.postgres_storage import (
    save_market_data,
    load_market_data,
)

from backend.ingestion.market_data import fetch_multiple_assets
from backend.processing.normalization import process_market_data
from backend.database.csv_storage import (
    save_processed_data,
    load_processed_data
)


def run_pipeline(
    symbols: list[str],
    period: str="5y",
    interval: str="1d"
) -> pd.DataFrame:
    raw_data=fetch_multiple_assets(symbols=symbols, period=period, interval=interval)
    processed_data=process_market_data(raw_data)
    expected_symbols=set(symbols)
    received_symbols=set(processed_data["symbol"].unique())

    if not processed_data.empty and expected_symbols == received_symbols:
        save_processed_data(processed_data)
        try:
            save_market_data(processed_data)
        except (SQLAlchemyError, KeyError):
            print("PostgreSQL unavailable.")

        print("Online mode")
        return processed_data
    else:
        print("Offline mode")
        try:
            cached_data = load_market_data()
            cached_data = cached_data[
            cached_data["symbol"].isin(symbols)
            ].reset_index(drop=True)
            cached_symbols = set(cached_data["symbol"].unique())
            if not cached_data.empty and cached_symbols == expected_symbols:
                print("Using PostgreSQL cache.")
                return cached_data
        except (SQLAlchemyError, KeyError):
            print("PostgreSQL unavailable.")     
        return load_processed_data()
        

