import pandas as pd

from backend.processing.normalization import (
    REQUIRED_COLUMNS,
    normalize_market_data,
    validate_market_data,
    process_market_data,
    validate_market_data_with_report,
)


def test_normalize_market_data():
    raw_data = pd.DataFrame(
        {
            "Open": [100.0],
            "High": [110.0],
            "Low": [95.0],
            "Close": [105.0],
            "Volume": [1000],
        },
        index=pd.DatetimeIndex(
            ["2026-12-17"], name="Date"
        ),
    )
    result = normalize_market_data(raw_data, "aapl")
    assert result["symbol"].iloc[0] == "AAPL"
    assert result["close"].iloc[0] == 105.0
    assert len(result) ==  1
    assert list(result.columns) == REQUIRED_COLUMNS

def test_validate_market_data():
    data = pd.DataFrame(
        {
            "date": pd.to_datetime(
                ["2026-12-15", "2026-12-16", "2026-12-17"]
            ).date,
            "symbol": ["AAPL", "AAPL", "AAPL"],
            "open": [100.0, 100.0, 100.0],
            "high": [110.0, 90.0, 110.0],
            "low": [95.0, 95.0, 95.0],
            "close": [105.0, 105.0, 105.0],
            "volume": [1000, 1000, -500],
        }
    )

    validated_data = validate_market_data(data)
    assert len(validated_data) == 1
    assert validated_data["date"].iloc[0] == pd.Timestamp("2026-12-15").date()
    assert validated_data["volume"].iloc[0] == 1000
    assert list(validated_data.columns) == REQUIRED_COLUMNS


def test_process_empty_market_data():
    market_data = {}
    processed_dict = process_market_data(market_data)
    assert processed_dict.empty
    assert list(processed_dict.columns) == REQUIRED_COLUMNS
    assert processed_dict.shape == (0, 7)

def test_validate_market_data_with_report():
    data = pd.DataFrame(
        {
            "date": pd.to_datetime([
                "2026-12-15",
                "2026-12-15",
                "2026-12-16",
                "2026-12-17",
            ]).date,
            "symbol": ["AAPL"] * 4,
            "open": [100.0, 100.0, 100.0, None],
            "high": [110.0, 110.0, 90.0, 110.0],
            "low": [95.0] * 4,
            "close": [105.0] * 4,
            "volume": [1000] * 4,
        }
    )

    validated_data, report = validate_market_data_with_report(data)

    assert len(validated_data) == 1
    assert report == {
        "total_records": 4,
        "missing_values": 1,
        "invalid_ohlcv": 1,
        "duplicate_records": 1,
        "valid_records": 1,
        "rejected_records": 3,
        "quality_score": 25.0,
    }


def test_empty_quality_report():
    data = pd.DataFrame(columns=REQUIRED_COLUMNS)

    validated_data, report = validate_market_data_with_report(data)

    assert validated_data.empty
    assert report["total_records"] == 0
    assert report["rejected_records"] == 0
    assert report["quality_score"] == 0.0