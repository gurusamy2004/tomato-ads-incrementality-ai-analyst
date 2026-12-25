import duckdb
from pathlib import Path

DB_PATH = Path("data/tomato_ads.duckdb")
RAW_DIR = Path("data/raw")
TABLES = ["orders", "ad_clicks", "ad_impressions", "campaigns", "restaurants", "sessions", "calendar"]

con = duckdb.connect(str(DB_PATH))
for table in TABLES:
    csv_file = RAW_DIR / f"{table}.csv"
    con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv_auto('{csv_file.as_posix()}');")
    count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"Loaded {table}: {count:,} rows")
con.close()
print(f"\nDatabase ready at {DB_PATH}")