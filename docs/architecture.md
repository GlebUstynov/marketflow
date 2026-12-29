# MarketFlow — Architecture

## Overview

MarketFlow is a Python application for collecting, processing,
storing and analyzing historical financial market data.

The backend is independent of the Streamlit interface. Data
processing, storage and financial calculations are handled
by separate modules.

## Data flow

```mermaid
flowchart TD
    A[Yahoo Finance] --> B[Data Ingestion]
    B --> C[Normalization and Validation]
    C --> D{All requested assets available?}
    D -->|Yes| E[PostgreSQL and CSV Storage]
    D -->|No| F[Offline Cache]
    G[(PostgreSQL)] --> F
    H[(CSV)] --> F
    E --> I[Analytics Service]
    F --> I
    I --> J[Streamlit Dashboard]
```

## Backend

| Module | Responsibility |
|---|---|
| `backend/ingestion/` | Historical market data retrieval |
| `backend/processing/` | Normalization and data validation |
| `backend/database/` | PostgreSQL, CSV storage and SQL queries |
| `backend/analytics/` | Financial indicators, risk metrics and anomaly detection |
| `backend/pipeline.py` | ETL orchestration and cache fallback |
| `backend/service.py` | Combined analytics service |

## Data storage

PostgreSQL stores normalized OHLCV records in the `market_data`
table. The primary key is `(symbol, date)`.

Existing records are updated through an upsert operation.

The processed CSV file is stored at:

`data/processed/market_data.csv`

PostgreSQL is optional. The application can operate using CSV
storage when a database connection is unavailable.

## Operating modes

### Online

Market data is retrieved from Yahoo Finance, normalized and
validated. When all requested assets are available, the
processed data is saved to CSV and, if configured, PostgreSQL.

### Offline

When online data is unavailable or incomplete, the pipeline
attempts to load previously stored data.

PostgreSQL is preferred when it contains all requested assets.
Otherwise, the cache with better asset coverage is selected.

Historical charts and analytics remain available in offline mode.

### Sample

If no usable market data is available, the application can
display synthetic sample data. Sample data is not persisted
as historical market data.

## Application

The Streamlit interface contains four pages:

- Overview — price charts, volume and relative performance.
- Analytics — returns, correlations, volatility and risk metrics.
- Anomalies — return and volume outlier detection.
- Data Pipeline — data sources, coverage and quality monitoring.

Plotly is used for interactive charts. Session state is used
to retain loaded data and analytics between interactions.

## Default configuration

- Assets: AAPL, AMD, MSFT, NVDA, SPY and TSLA
- Benchmark: SPY
- Historical period: 5 years
- Frequency: daily
- Trading days per year: 252

## Testing

The backend is covered by 59 automated pytest tests, including
financial calculations, normalization, risk metrics, anomaly
detection, storage and pipeline fallback scenarios.

## Current limitations

V1 uses a predefined list of assets.

Offline data may contain historical records outside the
original requested period. Cache freshness and dynamic asset
management are planned for V2.

The application provides historical analytics rather than
real-time trading or order execution.