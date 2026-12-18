import pandas as pd
from backend.database.csv_storage import (
    save_processed_data,
    load_processed_data,
)
from backend.processing.normalization import REQUIRED_COLUMNS


def test_save_and_load_processed_data(tmp_path):
    original_data = pd.DataFrame(
        {
            "date": [pd.Timestamp("2026-12-17").date()],
            "symbol": ["AAPL"],
            "open": [100.0],
            "high": [110.0],
            "low": [95.0],
            "close": [105.0],
            "volume": [1000],
        }
    )

    file_path = tmp_path/"test_data.csv"
    save_processed_data(original_data, file_path=str(file_path))
    assert file_path.exists()
    loaded_data = load_processed_data(str(file_path))
    pd.testing.assert_frame_equal(original_data, loaded_data)


def test_load_missing_file(tmp_path):
    file_path = tmp_path / "missing.csv"
    assert not file_path.exists()
    data_load_missing_file = load_processed_data(file_path)
    assert data_load_missing_file.empty
    assert list(data_load_missing_file.columns) == REQUIRED_COLUMNS