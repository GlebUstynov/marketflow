import pandas as pd
from time import perf_counter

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


    def __init__(
        self,
        symbols: list[str],
        period: str = "5y",
        interval: str = "1d",
    ) -> None:

        self.symbols = list(dict.fromkeys(
        symbol.strip().upper() for symbol in symbols
        ))

        self.period = period
        self.interval = interval
        self.quality_report: dict[str, int | float] = {}

        self.mode = "unknown"
        self.source = "unknown"
        self.execution_time = 0.0


    def run(self) -> pd.DataFrame:
        start_time = perf_counter()

        self.mode = "unknown"
        self.source = "unknown"
        self.quality_report = {}

        raw_data = self.extract()
        processed_data = self.transform(raw_data)

        if (
            not processed_data.empty
            and set(self.symbols)
            == set(processed_data["symbol"].unique())
        ):
            self.load(processed_data)
            self.mode = "online"
            self.source = "yahoo_finance"

            print("Online mode")
            result = processed_data

        else:
            self.mode = "offline"

            print("Offline mode")
            result = self.load_cached_data()

        self.execution_time = round(
            perf_counter() - start_time, 3
            )

        return result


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
            postgres_data = load_market_data()

            postgres_data = postgres_data[
                postgres_data["symbol"].isin(self.symbols)
            ].reset_index(drop=True)

            postgres_symbols = set(
                postgres_data["symbol"].unique()
            )

            if (
                not postgres_data.empty
                and postgres_symbols == set(self.symbols)
            ):
                self.source = "postgresql"
                print("Using PostgreSQL cache.")
                return postgres_data

        except (SQLAlchemyError, KeyError):
            print("PostgreSQL unavailable.")
            postgres_data = pd.DataFrame()

        csv_data = load_processed_data()

        csv_data = csv_data[
            csv_data["symbol"].isin(self.symbols)
        ].reset_index(drop=True)

        if (
            not postgres_data.empty
            and postgres_data["symbol"].nunique()
            >= csv_data["symbol"].nunique()
        ):
            self.source = "postgresql"
            return postgres_data

        self.source = "csv" if not csv_data.empty else "none"

        return csv_data
    
    def get_metadata(self, data: pd.DataFrame) -> dict:
        received_symbols = (
            sorted(data["symbol"].unique().tolist())
            if "symbol" in data.columns
            else []
        )

        missing_symbols = sorted(
            set(self.symbols) - set(received_symbols)
        )

        return {
            "mode": self.mode,
            "source": self.source,
            "requested_symbols": self.symbols.copy(),
            "received_symbols": received_symbols,
            "missing_symbols": missing_symbols,
            "records": len(data),
            "period": self.period,
            "interval": self.interval,
            "quality_report": (
                self.quality_report.copy()
                if self.mode == "online"
                else None
            ),
            "execution_time": self.execution_time,
        }



def run_pipeline_with_metadata(
    symbols: list[str],
    period: str = "5y",
    interval: str = "1d",
) -> tuple[pd.DataFrame, dict]:

    pipeline = MarketDataPipeline(
        symbols, period, interval
    )

    data = pipeline.run()
    metadata = pipeline.get_metadata(data)

    return data, metadata
