"""
extract.py  –  Data extraction layer.
Loads raw CSV data and (optionally) pushes to / pulls from PostgreSQL.
"""

import pandas as pd
from pathlib import Path
from typing import Optional

# SQLAlchemy is only needed for DB operations
try:
    from sqlalchemy import create_engine, text
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    SQLALCHEMY_AVAILABLE = False

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_csv(path: Optional[Path] = None) -> pd.DataFrame:
    """Load the raw transactions CSV into a DataFrame."""
    path = path or DATA_DIR / "transactions.csv"
    df = pd.read_csv(path, parse_dates=["date"])
    print(f"[extract] Loaded {len(df):,} rows from {path.name}")
    return df


def get_engine(connection_string: str):
    """Return a SQLAlchemy engine. Raises if SQLAlchemy not installed."""
    if not SQLALCHEMY_AVAILABLE:
        raise ImportError("sqlalchemy is required for database operations.")
    return create_engine(connection_string)


def load_from_db(engine, query: str) -> pd.DataFrame:
    """Execute a SQL query and return results as a DataFrame."""
    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn)
    print(f"[extract] DB query returned {len(df):,} rows")
    return df


def push_to_db(df: pd.DataFrame, table: str, engine, if_exists: str = "replace") -> None:
    """Write DataFrame to a database table."""
    df.to_sql(table, engine, if_exists=if_exists, index=False, chunksize=5000)
    print(f"[extract] Pushed {len(df):,} rows → table '{table}'")
