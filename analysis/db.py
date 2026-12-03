"""Load the CSVs into an in-memory DuckDB database and run the SQL files."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SQL_DIR = ROOT / "sql"
TABLES = ("customers", "orders", "ab_test_sessions")


def connect(data_dir: Path = DATA_DIR) -> duckdb.DuckDBPyConnection:
    """Return a DuckDB connection with one table per CSV file."""
    # An in-memory database: nothing to install, and every run starts clean from the CSV files.
    con = duckdb.connect()
    for table in TABLES:
        path = Path(data_dir) / f"{table}.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path} not found. Run `python -m analysis.generate` first.")
        # I escape quotes in the path so a folder name with an apostrophe can't break the SQL.
        literal = str(path).replace("'", "''")
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv_auto('{literal}', header = true)")
    return con


def sql(name: str) -> str:
    """The text of sql/<name>.sql."""
    return (SQL_DIR / f"{name}.sql").read_text()


def query(con: duckdb.DuckDBPyConnection, name: str) -> pd.DataFrame:
    """Run sql/<name>.sql and return the result as a DataFrame."""
    return con.execute(sql(name)).df()
