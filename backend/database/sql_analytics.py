import pandas as pd
from sqlalchemy import text

from backend.database.connection import get_engine

def get_market_summary() -> pd.DataFrame:
    engine = get_engine()

    query = text("""
        SELECT
            symbol,
            COUNT(*) AS total_records,
            MIN(date) AS first_date,
            MAX(date) AS last_date,
            MIN(close) AS min_price,
            MAX(close) AS max_price,
            AVG(volume) AS avg_volume
            FROM market_data
            GROUP BY symbol
            ORDER BY symbol;

    """)

    with engine.connect() as connection:
        data = pd.read_sql(query, connection)

    return data


def get_latest_prices() -> pd.DataFrame:
    engine = get_engine()

    query = text("""
        WITH ranked_prices AS (
            SELECT 
                symbol,
                date,
                close,
                ROW_NUMBER() OVER (
                    PARTITION BY symbol
                    ORDER BY date DESC
                ) AS rn
            FROM market_data
        )
        SELECT
            symbol,
            date,
            close
        FROM ranked_prices
        WHERE rn = 1
        ORDER BY symbol;
    """)

    with engine.connect() as connection:
        data = pd.read_sql(query, connection)

    return data



def get_daily_returns() -> pd.DataFrame:
    engine = get_engine()

    query = text("""
        WITH price_history AS (
            SELECT
                symbol,
                date,
                close,
                LAG(close) OVER (
                    PARTITION BY symbol
                    ORDER BY date
                ) AS previous_close
                FROM market_data
        )
        SELECT 
            symbol,
            date,
            close,
            previous_close,
            (close - previous_close)/ previous_close AS daily_return
        FROM price_history
        ORDER BY symbol, date
    """)

    with engine.connect() as connection:
        data = pd.read_sql(query, connection)

    return data