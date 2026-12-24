import pandas as pd
from pathlib import Path
from backend.processing.normalization import REQUIRED_COLUMNS


def save_processed_data(
    data: pd.DataFrame,
    file_path: str = "data/processed/market_data.csv"
) -> None:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(path, index=False)
    print(f"Saved {len(data)} processed data to {path}")


def load_processed_data(
    file_path: str = "data/processed/market_data.csv"
) -> pd.DataFrame:
    path=Path(file_path)
    if path.exists():
        print("File exists")
    else: 
        print(f"File not found {path}")
        return pd.DataFrame(columns=REQUIRED_COLUMNS)

    data=pd.read_csv(path, parse_dates=["date"])
    data["date"]=data["date"].dt.date
    print(f"Loaded {len(data)} records from {path}")
    return data
    