# MarketFlow

MarketFlow is a financial data engineering and risk analytics
application for collecting, processing and analyzing historical
market data.

The project combines an ETL pipeline, PostgreSQL and CSV storage,
financial analytics, statistical anomaly detection and an
interactive dashboard.

![MarketFlow Overview](docs/screenshots/overview.png)

## Features

### Market Overview

- Candlestick and line charts
- Historical prices and trading volume
- Daily and cumulative returns
- Relative asset performance
- Asset and date range filtering
- CSV export

### Financial & Risk Analytics

- Daily and cumulative returns
- Simple moving averages (SMA 20, 50 and 200)
- Rolling and annualized volatility
- Return correlation matrix
- Benchmark comparison against SPY
- Sharpe ratio
- Maximum drawdown
- Historical Value at Risk (95%)

### Anomaly Detection

- Return and volume anomaly detection
- Rolling Z-score analysis
- Configurable rolling window and threshold
- Positive and negative outlier classification
- Detected events and CSV export

### Data Pipeline

- Historical data retrieval from Yahoo Finance
- Data normalization and validation
- PostgreSQL storage with upsert operations
- Local CSV storage
- Automatic offline fallback
- Data coverage and quality monitoring
- Pipeline execution metadata

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application and backend development |
| pandas | Data processing and financial analytics |
| NumPy | Numerical and statistical calculations |
| yfinance | Historical market data retrieval |
| PostgreSQL | Persistent market data storage |
| SQLAlchemy | Database connectivity |
| Streamlit | Application interface |
| Plotly | Interactive visualizations |
| pytest | Automated testing |

## Architecture

MarketFlow separates data ingestion, processing, storage,
analytics and presentation into independent modules.

```mermaid
flowchart TD
    A[Yahoo Finance] --> B[Data Ingestion]
    B --> C[Normalization and Validation]
    C --> D{All requested assets available?}
    D -->|Yes| E[PostgreSQL and CSV Storage]
    D -->|No| F[Offline Cache]
    G[(PostgreSQL)] --> F
    H[(CSV)] --> F
    E --> I[Financial and Risk Analytics]
    F --> I
    I --> J[Streamlit Dashboard]
```

The application supports three operating modes:

- **Online** — retrieves and processes data from Yahoo Finance.
- **Offline** — loads previously stored data from PostgreSQL
  or CSV when online data is unavailable or incomplete.
- **Sample** — displays synthetic demonstration data when no
  usable market data is available.

PostgreSQL is optional. The application can operate using
local CSV storage without a database connection.

## Application Preview

### Financial & Risk Analytics

Financial indicators, asset correlations, benchmark comparison
and historical risk metrics.

![Analytics](docs/screenshots/analytics.png)

<details>
<summary>Moving averages and volatility</summary>

![Analytics Details](docs/screenshots/analytics_details.png)

</details>

### Anomaly Detection

Statistical detection of unusual returns and trading volumes
using rolling Z-scores.

![Anomalies](docs/screenshots/anomalies.png)

<details>
<summary>Detected events and rolling Z-score</summary>

![Anomalies Details](docs/screenshots/anomalies_details.png)

</details>

### Data Pipeline

Pipeline execution status, data coverage, validation results
and PostgreSQL connectivity.

![Data Pipeline](docs/screenshots/pipeline.png)

<details>
<summary>Offline mode and PostgreSQL fallback</summary>

Historical market data and analytics remain available when
Yahoo Finance is unavailable, provided that cached data exists.

![Offline Pipeline](docs/screenshots/offline.png)

![Offline Overview](docs/screenshots/offline_overview.png)

</details>

## Supported Assets

MarketFlow V1 includes the following assets:

| Symbol | Asset |
|---|---|
| AAPL | Apple |
| AMD | Advanced Micro Devices |
| MSFT | Microsoft |
| NVDA | NVIDIA |
| TSLA | Tesla |
| SPY | SPDR S&P 500 ETF Trust |

The default configuration uses five years of daily historical
data, with SPY as the market benchmark.

## Project Structure

```text
marketflow/
├── app/
│   ├── app.py
│   ├── charts.py
│   ├── components.py
│   ├── data_adapter.py
│   ├── filters.py
│   ├── pages_views.py
│   └── styles.py
├── backend/
│   ├── analytics/
│   │   ├── anomalies.py
│   │   ├── financial.py
│   │   └── risk.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── csv_storage.py
│   │   ├── postgres_storage.py
│   │   ├── schema.sql
│   │   └── sql_analytics.py
│   ├── ingestion/
│   │   └── market_data.py
│   ├── processing/
│   │   └── normalization.py
│   ├── pipeline.py
│   └── service.py
├── config/
├── data/
│   ├── raw/
│   └── processed/
├── docs/
│   ├── screenshots/
│   ├── architecture.md
│   └── data_contract.md
├── logs/
├── tests/
├── .gitignore
├── README.md
└── requirements.txt
```

## Installation

### Requirements

- Python 3.12
- Git
- PostgreSQL (optional)

Clone the repository:

```bash
git clone https://github.com/GlebUstynov/marketflow.git
cd marketflow
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running the Application

From the project root:

```bash
python -m streamlit run app/app.py
```

Open the application in your browser:

http://localhost:8501

The application retrieves market data automatically.
Previously downloaded data can be used when an online
connection is unavailable.

## PostgreSQL Setup

PostgreSQL is optional and is used for persistent storage
of historical market data.

The default database configuration is:

| Parameter | Value |
|---|---|
| Host | localhost |
| Port | 5432 |
| Database | marketflow |
| User | marketflow_user |
| Password | Environment variable |

To enable PostgreSQL storage:

1. Create a database named `marketflow`.
2. Create a PostgreSQL user named `marketflow_user`.
3. Ensure the user has the required database and schema permissions.
4. Execute `backend/database/schema.sql` in the `marketflow`
   database as `marketflow_user`.
5. Set the database password as an environment variable.

On Windows (PowerShell):

```powershell
$env:MARKETFLOW_DB_PASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "PostgreSQL password" -AsSecureString)).Password
```

On Linux or macOS (Bash):

```bash
read -rs -p "PostgreSQL password: " MARKETFLOW_DB_PASSWORD
export MARKETFLOW_DB_PASSWORD
echo
```

Start the application from the same terminal session:

```bash
python -m streamlit run app/app.py
```

Database credentials are not stored in the repository.

If PostgreSQL is unavailable or not configured, MarketFlow
continues working with local CSV storage.

## Data Quality

The ETL pipeline validates market data before storing it.

Validation includes:

- Missing and non-finite values
- Invalid OHLC relationships
- Non-positive prices
- Negative trading volumes
- Duplicate records
- Asset symbol normalization

Each record is uniquely identified by its asset symbol
and trading date.

The Data Pipeline page displays the number of loaded,
valid and rejected records, asset coverage and quality metrics.

## Testing

Run the automated test suite:

```bash
python -m pytest tests/ -v
```

V1 test results:

```text
59 passed
```

The tests cover:

- Data normalization and validation
- CSV storage
- Financial calculations
- Risk metrics
- Anomaly detection
- Online and offline pipeline scenarios
- Partial data availability
- Database unavailability
- Edge cases and invalid parameters
- Analytics service

## Documentation

- [System Architecture](docs/architecture.md)
- [Data Contract](docs/data_contract.md)

## Current Limitations

- V1 supports a predefined list of six assets.
- Data is based on historical daily observations.
- Offline data depends on previously stored records.
- Cached data may extend beyond the requested historical period.
- The application does not provide trade execution.

## Roadmap

### V2

- Dynamic asset search and selection
- On-demand historical data retrieval
- Support for additional stocks, ETFs and other asset classes
- Incremental database updates
- Improved caching and data freshness management
- Extended financial and statistical analytics
- Additional integration and application tests
- Backend architecture improvements

## Contributors

- **[Gleb Ustynov](https://github.com/GlebUstynov)** —
  Backend development, ETL pipeline, database architecture,
  financial and risk analytics, automated testing and integration.

- **[Artem](https://github.com/giga4ad)** —
  Application development, dashboard design and visualization.

## Project Status

**Version 1.0**

MarketFlow V1 provides an integrated historical market data
pipeline, analytical backend and interactive application.

Developed as a university project at the University of Latvia,
with further development planned for V2.