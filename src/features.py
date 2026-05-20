"""
features.py  –  Feature engineering with NumPy.
Computes moving averages, profit margin scores, volatility, and
customer-level metrics used for deeper analysis.
"""

import numpy as np
import pandas as pd


# ── Rolling / Moving Average Features ────────────────────────────────────────

def add_moving_averages(df: pd.DataFrame, windows: list[int] = [7, 30, 90]) -> pd.DataFrame:
    """
    Add rolling revenue moving averages for specified windows.
    Requires a daily aggregated series (one row per date).
    """
    df = df.sort_values("date").copy()
    for w in windows:
        df[f"revenue_ma_{w}d"] = (
            df["revenue"]
            .rolling(window=w, min_periods=1)
            .mean()
            .round(2)
        )
    return df


def daily_revenue_series(transactions: pd.DataFrame) -> pd.DataFrame:
    """Aggregate transactions to a daily revenue series."""
    daily = (
        transactions.groupby("date")
        .agg(
            revenue =("revenue", "sum"),
            profit  =("profit",  "sum"),
            orders  =("transaction_id", "count"),
        )
        .reset_index()
        .sort_values("date")
    )
    return add_moving_averages(daily)


# ── Profit Margin Score ───────────────────────────────────────────────────────

def profit_margin_score(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalise profit margin to a 0–100 score using MinMax scaling,
    then bucket into tiers: High / Medium / Low.
    """
    df = df.copy()
    margin = df["gross_margin_pct"].values
    mn, mx = margin.min(), margin.max()

    df["margin_score"] = np.where(
        mx == mn,
        50.0,
        np.round((margin - mn) / (mx - mn) * 100, 2),
    )
    df["margin_tier"] = pd.cut(
        df["margin_score"],
        bins=[-np.inf, 33, 66, np.inf],
        labels=["Low", "Medium", "High"],
    )
    return df


# ── Revenue Volatility ────────────────────────────────────────────────────────

def add_volatility(daily: pd.DataFrame, window: int = 30) -> pd.DataFrame:
    """Rolling std deviation of daily revenue as a volatility proxy."""
    daily = daily.copy()
    daily["revenue_volatility_30d"] = (
        daily["revenue"].rolling(window=window, min_periods=2).std().round(2)
    )
    return daily


# ── Customer-Level Features ───────────────────────────────────────────────────

def customer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build RFM-adjacent metrics per customer:
    recency (days since last purchase), frequency, monetary value.
    """
    snapshot = df["date"].max()

    rfm = (
        df.groupby("customer_id")
        .agg(
            last_purchase   =("date",           "max"),
            frequency       =("transaction_id", "count"),
            monetary        =("revenue",        "sum"),
            avg_order_value =("revenue",        "mean"),
            total_profit    =("profit",         "sum"),
        )
        .reset_index()
    )
    rfm["recency_days"] = (snapshot - rfm["last_purchase"]).dt.days
    rfm["avg_order_value"] = rfm["avg_order_value"].round(2)

    # Score each dimension 1–5 using quintiles
    for col, score_col, ascending in [
        ("recency_days", "recency_score",   True),   # lower = better
        ("frequency",    "frequency_score", False),
        ("monetary",     "monetary_score",  False),
    ]:
        labels = [5, 4, 3, 2, 1] if ascending else [1, 2, 3, 4, 5]
        rfm[score_col] = pd.qcut(rfm[col], q=5, labels=labels, duplicates="drop")

    rfm["rfm_score"] = (
        rfm[["recency_score", "frequency_score", "monetary_score"]]
        .astype(float)
        .sum(axis=1)
    )
    return rfm.sort_values("rfm_score", ascending=False)


# ── Pipeline entry point ──────────────────────────────────────────────────────

def run_feature_engineering(tables: dict) -> dict:
    """Extend the transform output with engineered features."""
    txn    = tables["transactions"]
    daily  = daily_revenue_series(txn)
    daily  = add_volatility(daily)

    txn_fe = profit_margin_score(txn)
    cust   = customer_features(txn)

    tables.update({
        "transactions":  txn_fe,
        "daily_series":  daily,
        "customer_rfm":  cust,
    })
    print(f"[features] daily_series: {len(daily)} days | customer_rfm: {len(cust):,} customers")
    return tables
