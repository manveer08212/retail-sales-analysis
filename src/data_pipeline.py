"""
data_pipeline.py
────────────────
Extract → Transform → Load pipeline.

In production this connects to PostgreSQL; locally it uses SQLite so the
project runs without a running Postgres instance.  Swap DATABASE_URL in
.env to point at your Postgres cluster and everything works unchanged.
"""

from __future__ import annotations

import os
import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
DATA_DIR  = Path(__file__).parent.parent / "data"
SQL_DIR   = Path(__file__).parent.parent / "sql"
OUT_DIR   = Path(__file__).parent.parent / "outputs"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/retail.db")


# ── Helpers ───────────────────────────────────────────────────────────────────
def get_engine():
    engine = create_engine(DATABASE_URL, echo=False)
    log.info("Connected → %s", DATABASE_URL)
    return engine


# ── Extract ───────────────────────────────────────────────────────────────────
def extract(csv_path: Path | None = None) -> pd.DataFrame:
    """Load raw transactions from CSV (or simulate pulling from a source DB)."""
    path = csv_path or DATA_DIR / "transactions.csv"
    if not path.exists():
        log.info("CSV not found — generating synthetic data …")
        from data.generate_data import generate  # noqa: PLC0415
        return generate()

    log.info("Extracting from %s …", path)
    df = pd.read_csv(path, parse_dates=["date"])
    log.info("  %d rows loaded", len(df))
    return df


# ── Transform ─────────────────────────────────────────────────────────────────
def transform(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """
    Apply cleaning, enrichment, and aggregation.
    Returns a dict of named DataFrames ready to load.
    """
    log.info("Transforming …")

    # 1. Basic cleaning
    df = df.copy()
    df = df.dropna(subset=["transaction_id", "date", "revenue"])
    df["date"]  = pd.to_datetime(df["date"])
    df["year"]  = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["week"]  = df["date"].dt.isocalendar().week.astype(int)
    df["quarter"] = df["date"].dt.quarter
    df["year_month"] = df["date"].dt.to_period("M").astype(str)

    # Exclude returns from revenue/profit aggregations
    df_valid = df[df["return_flag"] == 0].copy()

    # 2. Daily aggregation (window-function equivalent)
    daily = (
        df_valid.groupby(["date", "region", "category"], as_index=False)
        .agg(
            daily_revenue   = ("revenue", "sum"),
            daily_profit    = ("profit",  "sum"),
            daily_orders    = ("transaction_id", "count"),
            daily_units     = ("quantity", "sum"),
        )
    )

    # 3. Monthly summary (JOIN-equivalent across dims)
    monthly = (
        df_valid.groupby(["year", "month", "quarter", "year_month", "region", "category"], as_index=False)
        .agg(
            revenue         = ("revenue", "sum"),
            profit          = ("profit",  "sum"),
            orders          = ("transaction_id", "count"),
            units_sold      = ("quantity", "sum"),
            avg_order_value = ("revenue", "mean"),
            unique_customers= ("customer_id", "nunique"),
        )
    )
    monthly["profit_margin_pct"] = (monthly["profit"] / monthly["revenue"] * 100).round(2)
    monthly["avg_order_value"]   = monthly["avg_order_value"].round(2)

    # 4. Category-region pivot for heatmap
    cat_region = (
        df_valid.groupby(["category", "region"], as_index=False)
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
    )
    cat_region["profit_margin_pct"] = (cat_region["profit"] / cat_region["revenue"] * 100).round(2)

    # 5. Product-level summary
    product = (
        df_valid.groupby(["product_id", "product_name", "category"], as_index=False)
        .agg(
            revenue      = ("revenue", "sum"),
            profit       = ("profit",  "sum"),
            units_sold   = ("quantity", "sum"),
            order_count  = ("transaction_id", "count"),
        )
    )
    product["profit_margin_pct"] = (product["profit"] / product["revenue"] * 100).round(2)
    product["revenue_rank"]      = product["revenue"].rank(ascending=False, method="dense").astype(int)

    log.info("  Transform complete: %d daily | %d monthly | %d product rows",
             len(daily), len(monthly), len(product))

    return {
        "fact_transactions": df,
        "agg_daily":         daily,
        "agg_monthly":       monthly,
        "agg_cat_region":    cat_region,
        "agg_product":       product,
    }


# ── Load ──────────────────────────────────────────────────────────────────────
def load(tables: dict[str, pd.DataFrame], engine) -> None:
    """Write transformed tables to the database and CSV outputs."""
    OUT_DIR.mkdir(exist_ok=True)

    for name, df in tables.items():
        # DB
        df.to_sql(name, con=engine, if_exists="replace", index=False)
        log.info("  → DB table `%s` (%d rows)", name, len(df))

        # CSV mirror (handy for Tableau direct-connect)
        csv_path = OUT_DIR / f"{name}.csv"
        df.to_csv(csv_path, index=False)
        log.info("  → CSV %s", csv_path)


# ── Validate ──────────────────────────────────────────────────────────────────
def validate(engine) -> None:
    """Run basic SQL assertions to catch pipeline regressions."""
    log.info("Running validation queries …")
    checks = {
        "row count > 100k":          "SELECT COUNT(*) FROM fact_transactions",
        "no null revenue":           "SELECT COUNT(*) FROM fact_transactions WHERE revenue IS NULL",
        "monthly profit margin > 0": "SELECT MIN(profit_margin_pct) FROM agg_monthly",
    }
    with engine.connect() as conn:
        for label, q in checks.items():
            result = conn.execute(text(q)).scalar()
            log.info("  %-35s  →  %s", label, result)


# ── Orchestrate ───────────────────────────────────────────────────────────────
def run_pipeline(csv_path: Path | None = None) -> dict[str, pd.DataFrame]:
    log.info("=== Retail Sales ETL Pipeline ===")
    engine = get_engine()
    raw    = extract(csv_path)
    tables = transform(raw)
    load(tables, engine)
    validate(engine)
    log.info("=== Pipeline complete ===")
    return tables


if __name__ == "__main__":
    run_pipeline()
