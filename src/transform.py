"""
transform.py  –  Data transformation & aggregation pipeline.
Performs cleaning, joins, and SQL-style aggregations with Pandas.
"""

import pandas as pd
import numpy as np


# ── Cleaning ──────────────────────────────────────────────────────────────────

def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Validate types, remove dupes, handle nulls."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df.drop_duplicates(subset="transaction_id", inplace=True)
    df.dropna(subset=["revenue", "profit", "category"], inplace=True)

    # Clip negative values
    for col in ["revenue", "profit", "unit_price", "cost_per_unit"]:
        df[col] = df[col].clip(lower=0)

    print(f"[transform] clean → {len(df):,} rows")
    return df


# ── Derived columns ───────────────────────────────────────────────────────────

def add_time_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Decompose date into useful time dimensions."""
    df = df.copy()
    df["year"]       = df["date"].dt.year
    df["month"]      = df["date"].dt.month
    df["quarter"]    = df["date"].dt.quarter
    df["week"]       = df["date"].dt.isocalendar().week.astype(int)
    df["day_of_week"]= df["date"].dt.dayofweek          # 0=Mon
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
    df["month_year"] = df["date"].dt.to_period("M").astype(str)
    return df


def add_revenue_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add revenue-adjacent computed columns."""
    df = df.copy()
    df["gross_margin_pct"] = np.where(
        df["revenue"] > 0,
        (df["profit"] / df["revenue"] * 100).round(2),
        0.0,
    )
    df["revenue_after_return"] = df["revenue"] * (1 - df["return_flag"])
    df["profit_after_return"]  = df["profit"]  * (1 - df["return_flag"])
    return df


# ── Aggregations (mirroring the SQL queries) ──────────────────────────────────

def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly revenue, profit, and transaction count by region."""
    agg = (
        df[df["return_flag"] == 0]
        .groupby(["month_year", "region"])
        .agg(
            total_revenue    =("revenue", "sum"),
            total_profit     =("profit",  "sum"),
            transaction_count=("transaction_id", "count"),
        )
        .reset_index()
        .sort_values(["month_year", "region"])
    )
    agg["profit_margin_pct"] = (agg["total_profit"] / agg["total_revenue"] * 100).round(2)
    # Running total per region
    agg["running_revenue"] = agg.groupby("region")["total_revenue"].cumsum()
    return agg


def category_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Revenue, profit, AOV, and rank by product category."""
    agg = (
        df.groupby("category")
        .agg(
            total_revenue     =("revenue",         "sum"),
            total_profit      =("profit",           "sum"),
            avg_discount_pct  =("discount",         lambda x: (x.mean() * 100).round(2)),
            unique_customers  =("customer_id",      "nunique"),
            transaction_count =("transaction_id",   "count"),
        )
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )
    agg["revenue_rank"]    = agg["total_revenue"].rank(ascending=False).astype(int)
    agg["profit_margin_pct"] = (agg["total_profit"] / agg["total_revenue"] * 100).round(2)
    return agg


def seasonal_heatmap_data(df: pd.DataFrame) -> pd.DataFrame:
    """Quarter × Category revenue for heatmap visualization."""
    return (
        df.groupby(["year", "quarter", "category"])
        .agg(
            revenue   =("revenue",  "sum"),
            units_sold=("quantity", "sum"),
        )
        .reset_index()
        .sort_values(["year", "quarter", "revenue"], ascending=[True, True, False])
    )


def channel_effectiveness(df: pd.DataFrame) -> pd.DataFrame:
    """Conversion-style metrics per sales channel."""
    agg = (
        df.groupby("channel")
        .agg(
            transactions  =("transaction_id", "count"),
            total_revenue =("revenue",        "sum"),
            avg_revenue   =("revenue",        "mean"),
            avg_discount  =("discount",       "mean"),
            returns       =("return_flag",    "sum"),
        )
        .reset_index()
    )
    agg["return_rate_pct"] = (agg["returns"] / agg["transactions"] * 100).round(2)
    agg["avg_discount_pct"] = (agg["avg_discount"] * 100).round(2)
    return agg.sort_values("total_revenue", ascending=False)


# ── Pipeline entry point ──────────────────────────────────────────────────────

def run_pipeline(raw: pd.DataFrame) -> dict:
    """
    Full transform pipeline.
    Returns a dict of named DataFrames ready for feature engineering or viz.
    """
    df = clean(raw)
    df = add_time_columns(df)
    df = add_revenue_columns(df)

    return {
        "transactions":        df,
        "monthly_trend":       monthly_trend(df),
        "category_performance":category_performance(df),
        "seasonal_heatmap":    seasonal_heatmap_data(df),
        "channel_effectiveness":channel_effectiveness(df),
    }
