# MarketFlow — Data Contract

## Core market data

Each record represents one asset on one trading date.

| Column | Type | Nullable |
|---|---|---|
| `date` | Date | No |
| `symbol` | String | No |
| `open` | Float | No |
| `high` | Float | No |
| `low` | Float | No |
| `close` | Float | No |
| `volume` | Integer | No |

The combination of `symbol` and `date` uniquely identifies
a market data record.

## Validation rules

- Asset symbols are normalized to uppercase.
- Core fields must not contain missing values.
- Numeric values must be finite.
- Prices must be greater than zero.
- Trading volume must be non-negative.
- High must be greater than or equal to open, close and low.
- Low must be less than or equal to open and close.
- Duplicate records are removed.
- Records are sorted by symbol and date.

Market data is retrieved with adjusted OHLC prices.
Missing trading dates are not generated artificially.

## Financial indicators

The analytics service extends the core market data with
the following columns:

| Column | Description |
|---|---|
| `daily_return` | Daily percentage return |
| `cumulative_return` | Compounded cumulative return |
| `sma_20` | 20-period simple moving average |
| `sma_50` | 50-period simple moving average |
| `sma_200` | 200-period simple moving average |
| `rolling_volatility` | Rolling standard deviation of daily returns |
| `annualized_volatility` | Annualized rolling volatility |
| `benchmark_return` | Daily benchmark return |
| `excess_return` | Asset return minus benchmark return |

Returns and volatility are stored as decimal values.

For example, `0.025` represents `2.5%`.

Rolling indicators remain missing until sufficient
historical observations are available.

## Risk metrics

The risk summary contains one record per asset.

| Column | Description |
|---|---|
| `symbol` | Asset ticker |
| `sharpe_ratio` | Annualized risk-adjusted return |
| `max_drawdown` | Maximum historical peak-to-trough decline |
| `historical_var` | Historical daily Value at Risk |

Default parameters:

- Risk-free rate: 0.0
- Trading days per year: 252
- VaR confidence level: 95%

## Anomaly detection

Return and volume anomalies are calculated independently
for each asset using rolling Z-scores.

| Column | Description |
|---|---|
| `return_rolling_mean` | Historical rolling mean of returns |
| `return_rolling_std` | Historical rolling standard deviation |
| `return_zscore` | Return Z-score |
| `is_return_anomaly` | Return anomaly flag |
| `volume_rolling_mean` | Historical rolling mean of volume |
| `volume_rolling_std` | Historical rolling standard deviation |
| `volume_zscore` | Volume Z-score |
| `is_volume_anomaly` | Volume anomaly flag |

The default rolling window is 20 observations and the
default absolute Z-score threshold is 3.0.

Rolling statistics use previous observations to avoid
including the current observation in its own reference window.

## Analytics service output

`build_analytics()` returns four DataFrames:

| Key | Content |
|---|---|
| `market_data` | Enriched OHLCV data and indicators |
| `risk_summary` | Risk metrics per asset |
| `correlation_matrix` | Correlations between daily asset returns |
| `anomaly_summary` | Anomaly counts and rates per asset |

## Pipeline metadata

`run_pipeline_with_metadata()` returns market data and
a dictionary containing execution information.

| Field | Description |
|---|---|
| `mode` | Online or offline |
| `source` | Selected data source |
| `requested_symbols` | Requested assets |
| `received_symbols` | Available assets |
| `missing_symbols` | Unavailable assets |
| `records` | Number of returned records |
| `period` | Requested historical period |
| `interval` | Requested data frequency |
| `quality_report` | Online data validation results |
| `execution_time` | Pipeline runtime in seconds |

The quality report is unavailable in offline mode.

## Storage

PostgreSQL stores core market data in the `market_data` table.

CSV storage uses:

`data/processed/market_data.csv`

CSV files contain column headers without an additional
DataFrame index.

Financial indicators and risk metrics are calculated
during the analytics stage.

## Contract version

Version 1.0