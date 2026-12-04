# MarketFlow V1 — System Architecture

## 1. System Overview

MarketFlow is a financial data engineering and risk analytics platform designed to collect, process, store and analyze historical financial market data.

## 2. Data Pipeline

Yahoo Finance → Data Ingestion → Data Processing → PostgreSQL → Financial Analytics → Streamlit Dashboard

## 3. Backend Components

- **Ingestion:** Retrieval of historical market data using yfinance.
- **Processing:** Data cleaning, normalization and quality validation.
- **Database:** Persistent storage and retrieval using PostgreSQL and SQLAlchemy.
- **Analytics:** Financial indicators, returns and risk metrics.
- **Testing:** Automated verification of backend functionality using pytest.

## 4. Database Architecture

Planned core tables:

- `assets`
- `market_prices`
- `ingestion_runs`
- `data_quality_logs`

## 5. Application Components

- Streamlit application and navigation.
- Interactive Plotly visualizations.
- Asset selection and date filters.
- Financial metrics and risk indicators.
- Data export.

## 6. Asset Coverage

Prototype: AAPL, NVDA, SPY.

Target V1 coverage: AAPL, NVDA, MSFT, TSLA, JPM, V, MA, SPY, BTC-USD, ETH-USD.

## 7. Development Responsibilities

**Gleb:** Backend, ETL, database development, financial analytics and backend testing.

**Artem:** Application development, visualization, user interface and application testing.

**Shared:** Architecture, integration, documentation and final verification.

## 8. Development Workflow

- `main` — stable integrated version.
- `dev/backend` — backend development.
- `dev/app` — application development.
- Integration through reviewed Pull Requests.

## 9. Development Milestones

- December 8, 2026 — Initial demonstration.
- December 15, 2026 — MVP.
- December 22, 2026 — MarketFlow V1.
