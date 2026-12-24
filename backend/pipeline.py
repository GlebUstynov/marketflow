import pandas as pd

from sqlalchemy.exc import SQLAlchemyError

from backend.database.postgres_storage import (
    save_market_data,
    load_market_data,
)

from backend.ingestion.market_data import fetch_multiple_assets
from backend.processing.normalization import process_market_data_with_report
from backend.database.csv_storage import (
    save_processed_data,
    load_processed_data
)


def run_pipeline(
    symbols: list[str],
    period: str = "5y",
    interval: str = "1d"
) -> pd.DataFrame:
    pipeline = MarketDataPipeline(symbols, period, interval)
    return pipeline.run()



class MarketDataPipeline:


    def __init__(self, symbols: list[str], period: str = "5y", interval: str = "1d" ) -> None:

        self.symbols = list(dict.fromkeys(
            symbol.strip().upper() for symbol in symbols
        ))
        self.period = period
        self.interval = interval
        self.quality_report: dict[str, int | float] = {}


    def run(self) -> pd.DataFrame:
        raw_data = self.extract()
        processed_data = self.transform(raw_data)
        if not processed_data.empty and set(self.symbols) == set(processed_data["symbol"].unique()):
            self.load(processed_data)
            print("Online mode")
            return processed_data
        else:
            print("Offline mode")
            return self.load_cached_data()


    def extract(self) -> dict[str, pd.DataFrame]:
        return fetch_multiple_assets(self.symbols, self.period, self.interval)


    def transform(
    self, raw_data: dict[str, pd.DataFrame]
    ) -> pd.DataFrame:
        processed_data, self.quality_report = (
        process_market_data_with_report(raw_data)
    )
        return processed_data


    def load(self, data: pd.DataFrame) -> None:
        save_processed_data(data)
        try: 
            save_market_data(data)
        except(SQLAlchemyError, KeyError):
            print("PostgreSQL unavailable.")

    def load_cached_data(self) -> pd.DataFrame:
        try:
            cached_data = load_market_data()
            cached_data = cached_data[
            cached_data["symbol"].isin(self.symbols)
            ].reset_index(drop=True)

            cached_symbols = set(cached_data["symbol"].unique())

            if not cached_data.empty and cached_symbols == set(self.symbols):
                print("Using PostgreSQL cache.")
                return cached_data

        except (SQLAlchemyError, KeyError):
            print("PostgreSQL unavailable.")

        cached_data = load_processed_data()

        cached_data = cached_data[
            cached_data["symbol"].isin(self.symbols)
        ].reset_index(drop=True)

        return cached_data