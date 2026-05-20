"""
feature_engineering.py
──────────────────────
NumPy-powered feature engineering on top of the aggregated pipeline output.
Features produced here feed both the EDA notebook and the Tableau extracts.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)


# ── Moving Averages ───────────────────────────────────────────────────────────
def add_moving_averages(
    df: pd.DataFrame,
    date_col: str = "date",
    value_col: str = "daily_revenue",
    windows: list[int] | None = None,
    group_cols: list[str] | None = None,
) -> pd.DataFrame:
    """
    Compute rolling moving averages for a time-series DataFrame.

    Parameters
    ----------
    df          : Daily or weekly time-series DataFrame.
    date_col    : Name of the date column.
    value_col   : Column to smooth.
    windows     : Rolling window sizes in days (default [7, 30, 90]).
    group_cols  : Optional grouping (e.g. ['region', 'category']).

    Returns
    -------
    df with new columns ``{value_col}_ma{w}`` for each window.
    """
    windows = windows or [7, 30, 90]
    df = df.copy().sort_values(date_col)

    def _rolling(group: pd.DataFrame) -> pd.DataFrame:
        for w in windows:
            group[f"{value_col}_ma{w}"] = (
                group[value_col]
                .rolling(window=w, min_periods=1)
                .mean()
                .round(2)
            )
        return group

    if group_cols:
        df = df.groupby(group_cols, group_keys=False).apply(_rolling)
    else:
        df = _rolling(df)

    log.info("Moving averages added: windows=%s on '%s'", windows, value_col)
    return df


# ── Profit Margin Score ───────────────────────────────────────────────────────
def profit_margin_score(
    df: pd.DataFrame,
    revenue_col: str = "revenue",
    profit_col: str  = "profit",
) -> pd.DataFrame:
    """
    Add a normalised profit-margin score ∈ [0, 1] using min-max scaling,
    plus a categorical label (Low / Medium / High / Star).

    Formula
    -------
    raw_margin  = profit / revenue
    score       = (raw_margin − min) / (max − min)
    """
    df = df.copy()
    df["profit_margin_pct"] = (df[profit_col] / df[revenue_col] * 100).round(2)

    margin_min = df["profit_margin_pct"].min()
    margin_max = df["profit_margin_pct"].max()

    df["margin_score"] = (
        (df["profit_margin_pct"] - margin_min) / (margin_max - margin_min)
    ).round(4)

    df["margin_tier"] = pd.cut(
        df["margin_score"],
        bins  = [0.00, 0.25, 0.50, 0.75, 1.01],
        labels= ["Low", "Medium", "High", "Star"],
        right = False,
    )

    log.info("Profit margin scores computed (min=%.1f%%, max=%.1f%%)", margin_min, margin_max)
    return df


# ── Seasonality Index ─────────────────────────────────────────────────────────
def seasonality_index(
    df: pd.DataFrame,
    month_col: str  = "month",
    value_col: str  = "revenue",
) -> pd.DataFrame:
    """
    Compute a month-level seasonality index relative to the overall mean.

    Index = monthly_avg / overall_avg
    >1 → above-average month, <1 → below-average month.
    """
    overall_mean   = df[value_col].mean()
    monthly_means  = df.groupby(month_col)[value_col].mean()
    idx            = (monthly_means / overall_mean).round(4)

    result = idx.rename("seasonality_index").reset_index()
    month_names = {1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",
                   7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec"}
    result["month_name"] = result[month_col].map(month_names)

    log.info("Seasonality index computed over %d months", len(result))
    return result


# ── YoY Growth ────────────────────────────────────────────────────────────────
def yoy_growth(
    df: pd.DataFrame,
    year_col: str   = "year",
    month_col: str  = "month",
    value_col: str  = "revenue",
    group_cols: list[str] | None = None,
) -> pd.DataFrame:
    """
    Year-over-year growth rate (%) for each year/month combination.
    """
    keys = (group_cols or []) + [year_col, month_col]
    agg  = df.groupby(keys)[value_col].sum().reset_index()
    agg  = agg.sort_values(keys)

    lag_keys = (group_cols or []) + [month_col]
    agg["prev_year_value"] = agg.groupby(lag_keys)[value_col].shift(1)
    agg["yoy_growth_pct"]  = (
        (agg[value_col] - agg["prev_year_value"]) / agg["prev_year_value"] * 100
    ).round(2)

    log.info("YoY growth computed (%d rows)", len(agg))
    return agg


# ── Composite Feature Builder ─────────────────────────────────────────────────
def build_all_features(
    daily: pd.DataFrame,
    monthly: pd.DataFrame,
    product: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """
    Convenience wrapper — runs all feature engineers and returns a results dict.
    """
    # Daily moving averages (national + per-region)
    daily_ma = add_moving_averages(
        daily.groupby("date", as_index=False).agg(
            daily_revenue=("daily_revenue", "sum"),
            daily_profit =("daily_profit",  "sum"),
            daily_orders =("daily_orders",  "sum"),
        ),
        date_col  = "date",
        value_col = "daily_revenue",
        windows   = [7, 30, 90],
    )

    daily_ma_region = add_moving_averages(
        daily, date_col="date", value_col="daily_revenue",
        windows=[7, 30], group_cols=["region"],
    )

    # Profit margin scores
    product_scored  = profit_margin_score(product)
    monthly_scored  = profit_margin_score(monthly)

    # Seasonality
    season_idx = seasonality_index(monthly, value_col="revenue")

    # YoY growth
    yoy = yoy_growth(monthly, group_cols=["region"])

    return {
        "daily_ma":         daily_ma,
        "daily_ma_region":  daily_ma_region,
        "product_scored":   product_scored,
        "monthly_scored":   monthly_scored,
        "seasonality_index":season_idx,
        "yoy_growth":       yoy,
    }
