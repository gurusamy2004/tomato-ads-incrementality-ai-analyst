import pandas as pd
from pathlib import Path

RAW_DIR = Path("data/raw")
FILES = [
    "orders.csv",
    "ad_clicks.csv",
    "ad_impressions.csv",
    "campaigns.csv",
    "restaurants.csv",
    "sessions.csv",
    "calendar.csv",
]

for file_name in FILES:
    file_path = RAW_DIR / file_name
    if file_path.exists():
        df = pd.read_csv(file_path)
        print(f"\n{'='*50}")
        print(f"FILE: {file_name} | Rows: {len(df):,} | Columns: {len(df.columns)}")
        print(f"Columns: {list(df.columns)}")
        missing = df.isnull().sum()
        missing = missing[missing > 0]
        if not missing.empty:
            print(f"Missing values:\n{missing}")
    else:
        print(f"\n[MISSING] {file_name} not found in {RAW_DIR}")