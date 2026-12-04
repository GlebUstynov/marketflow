# MarketFlow V1 — Data Contract

## 1. Overview

This document defines the standardized financial data structure shared between the backend, analytics engine and application components.

## 2. Core Market Data Schema

| Column | Data Type | Nullable | Description |
| --- | --- | --- | --- |
| date | Date | No | Trading date (YYYY-MM-DD) |
| symbol | String | No | Financial asset ticker |
| open | Float | No | Opening price |
| high | Float | No | Highest price |
| low | Float | No | Lowest price |
| close | Float | No | Closing price |
| volume | Integer | No | Trading volume |

## 3. Analytics Schema

| Column | Data Type | Nullable | Description |
| --- | --- | --- | --- |
| daily_return | Float | Yes | Daily percentage return in decimal format |
| cumulative_return | Float | No | Cumulative return in decimal format |
| ma_20 | Float | Yes | 20-period moving average |
| volatility_20 | Float | Yes | 20-period volatility |

## 4. Data Quality Rules

- Each record represents one asset for one trading date.
- The combination of date and symbol must be unique.
- Asset symbols must be standardized to uppercase.
- Core market data must not contain missing values.
- Price values must be positive.
- Trading volume must be non-negative.
- High must be greater than or equal to open, close and low.
- Low must be less than or equal to open, close and high.
- Records must be sorted by symbol and date.

## 5. Analytics Conventions

- Returns are represented as decimal values.
- A return of 0.025 represents 2.5%.
- Missing rolling indicators must remain null until sufficient historical observations are available.
- Financial indicators must be calculated independently for each asset.

## 6. Market Data Conventions

- Data frequency: daily.
- Price convention: adjusted OHLC prices.
- Missing trading dates must not be artificially generated.
- Trading volume is provided by the original data source.

## 7. Data Exchange

- Raw data location: `data/raw/`
- Processed data location: `data/processed/`
- Initial exchange format: CSV.
- CSV encoding: UTF-8.
- CSV delimiter: comma.
- CSV files must include column headers.
- DataFrame indexes must not be exported as additional columns.
- Analytics columns are introduced during the analytics stage.

## 8. Prototype Coverage

- AAPL
- NVDA
- SPY

## 9. Contract Version

Version: 1.0

Changes to this contract must be coordinated between backend and application developers.
