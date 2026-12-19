from unittest.mock import patch

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from backend.pipeline import run_pipeline



def test_pipeline_online_mode():
    raw_data = {
        "AAPL": pd.DataFrame(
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
    }

    with (
        patch(
            "backend.pipeline.fetch_multiple_assets",
            return_value=raw_data
        ),
        patch("backend.pipeline.save_processed_data") as mock_save,
        patch("backend.pipeline.load_processed_data") as mock_load,
        patch("backend.pipeline.save_market_data") as mock_db_save,
        patch("backend.pipeline.load_market_data") as mock_db_load,
    ):
        pipeline_res = run_pipeline(["AAPL"])
        assert len(pipeline_res) == 1
        assert pipeline_res["symbol"].iloc[0] == "AAPL"
        mock_db_save.assert_called_once()
        mock_db_load.assert_not_called()
        mock_save.assert_called_once()
        mock_load.assert_not_called()


def test_pipeline_offline_mode():
    cached_data = pd.DataFrame(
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

    with (
        patch(
            "backend.pipeline.fetch_multiple_assets",
            return_value={},
        ),
        patch("backend.pipeline.save_processed_data") as mock_save,
        patch("backend.pipeline.load_processed_data") as mock_load,
        patch("backend.pipeline.save_market_data") as mock_db_save,
        patch(
            "backend.pipeline.load_market_data",
            return_value=cached_data,
        ) as mock_db_load,
    ):
        pipeline_result = run_pipeline(["AAPL"])

        pd.testing.assert_frame_equal(pipeline_result, cached_data)

        mock_save.assert_not_called()
        mock_load.assert_not_called()
        mock_db_save.assert_not_called()
        mock_db_load.assert_called_once()


def test_pipeline_partial_data():
    raw_data = {
        "AAPL": pd.DataFrame(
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
    }

    cached_data = pd.DataFrame(
        {
            "date": pd.to_datetime(
                ["2026-12-16", "2026-12-16"]
            ).date,
            "symbol": ["AAPL", "NVDA"],
            "open": [100.0, 150.0],
            "high": [110.0, 160.0],
            "low": [95.0, 145.0],
            "close": [105.0, 155.0],
            "volume": [1000, 2000],
        }
    )

    with (
        patch(
            "backend.pipeline.fetch_multiple_assets",
            return_value=raw_data,
        ),
        patch("backend.pipeline.save_processed_data") as mock_save,
        patch(
            "backend.pipeline.load_processed_data",
            return_value=cached_data,
        ) as mock_load,
        patch("backend.pipeline.save_market_data") as mock_db_save,
        patch(
            "backend.pipeline.load_market_data",
            return_value=cached_data.iloc[:1],
        ) as mock_db_load,
    ):
        pipeline_result = run_pipeline(["AAPL", "NVDA"])

        pd.testing.assert_frame_equal(pipeline_result, cached_data)

        mock_save.assert_not_called()
        mock_db_save.assert_not_called()
        mock_db_load.assert_called_once()
        mock_load.assert_called_once()



def test_pipeline_database_unavailable():
    cached_data = pd.DataFrame(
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

    with (
        patch(
            "backend.pipeline.fetch_multiple_assets",
            return_value={},
        ),
        patch("backend.pipeline.save_processed_data") as mock_save,
        patch(
            "backend.pipeline.load_processed_data",
            return_value=cached_data,
        ) as mock_load,
        patch("backend.pipeline.save_market_data") as mock_db_save,
        patch(
            "backend.pipeline.load_market_data",
            side_effect=SQLAlchemyError("Database unavailable"),
        ) as mock_db_load,
    ):
        pipeline_result = run_pipeline(["AAPL"])

        pd.testing.assert_frame_equal(pipeline_result, cached_data)

        mock_save.assert_not_called()
        mock_db_save.assert_not_called()
        mock_db_load.assert_called_once()
        mock_load.assert_called_once()