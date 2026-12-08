# Retrieve and verify historical market data from Yahoo Finance.

import pandas as pd
import yfinance as yf

def fetch_market_data(
        symbol: str,
        period: str = "5y",
        interval: str = "1d"
) -> pd.DataFrame:
    asset = yf.Ticker(symbol)
    data = asset.history(
    period=period,
    interval=interval,
    auto_adjust = True,
    actions = False
    )
    return data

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



