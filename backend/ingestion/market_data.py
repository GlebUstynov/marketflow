# Retrieve and verify historical market data from Yahoo Finance.

import pandas as pd
import yfinance as yf

def fetch_market_data(
    symbol: str,
    period: str = "5y",
    interval: str = "1d"
) -> pd.DataFrame:
    try: 
        asset=yf.Ticker(symbol)
        data = asset.history(
            period=period,
            interval=interval,
            auto_adjust=True,
            actions=False
        )
        return data 
    except Exception as error:
        print(f"Error fetching data for {symbol}: {error}")
        return pd.DataFrame()

def fetch_multiple_assets(
        symbols: list[str],
        period: str = "5y",
        interval: str = "1d"
) -> dict[str, pd.DataFrame]:
    market_data = {}
    for symb in symbols:
        data = fetch_market_data(symb, period, interval)
        if data.empty:
            print(f"No data received for {symb}")
            continue
        
        market_data[symb] = data

    return market_data



if __name__ == "__main__":
    data = fetch_market_data("AAPL")

    if data.empty:
        print("No data received")
    else:
        print(data.columns)
        print(data.dtypes)
        print(data.head())
        print(data.index)
        print(data.shape)


        data.to_csv("data/raw/AAPL.csv")

        saved_data = pd.read_csv("data/raw/AAPL.csv")
        print(saved_data.head())
        print(saved_data.shape)


