import pandas as pd
from sqlalchemy import text

from backend.database.connection import get_engine
from backend.processing.normalization import REQUIRED_COLUMNS


def save_market_data(data: pd.DataFrame) -> None:
    if data.empty:
        print("Processed 0 records.")
        return

    engine = get_engine()
    records = data[REQUIRED_COLUMNS].to_dict(orient="records")

    query = text(""" 
        INSERT INTO market_data(date, symbol, open, high, low, close, volume)
        VALUES (:date, :symbol, :open, :high, :low, :close, :volume)
        ON CONFLICT (symbol, date)
        DO UPDATE SET
            open = EXCLUDED.open,
            high = EXCLUDED.high,
            low = EXCLUDED.low,
            close = EXCLUDED.close,
            volume = EXCLUDED.volume;
    """) 
    
    with engine.begin() as connection:
        connection.execute(query, records)

    print(f"Processed {len(records)} records.")


def load_market_data() -> pd.DataFrame:
    engine = get_engine()
    query = text("""
        SELECT date, symbol, open, high, low, close, volume
        FROM market_data
        ORDER BY symbol, date

    """)
    with engine.connect() as connection:
        data = pd.read_sql(query, connection)

    data["date"] = pd.to_datetime(data["date"]).dt.date

    print(f"Loaded {len(data)} records from PostgreSQL.")
    return data

    