"""
visualization.py
────────────────
Matplotlib / Seaborn EDA visualizations.
All charts are saved to outputs/plots/ and optionally displayed inline.
"""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

log = logging.getLogger(__name__)

OUT_DIR = Path(__file__).parent.parent / "outputs" / "plots"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Style ─────────────────────────────────────────────────────────────────────
PALETTE = {
    "primary":   "#2563EB",
    "secondary": "#7C3AED",
    "accent":    "#059669",
    "warning":   "#D97706",
    "danger":    "#DC2626",
    "neutral":   "#6B7280",
    "bg":        "#F8FAFC",
}
REGION_COLORS  = sns.color_palette("tab10", 5)
CATEGORY_COLORS= sns.color_palette("Set2",  6)

def _apply_style():
    plt.rcParams.update({
        "figure.facecolor":  PALETTE["bg"],
        "axes.facecolor":    "white",
        "axes.spines.top":   False,
        "axes.spines.right": False,
        "axes.grid":         True,
        "grid.alpha":        0.3,
        "font.family":       "DejaVu Sans",
        "axes.titleweight":  "bold",
        "axes.titlesize":    13,
        "axes.labelsize":    11,
        "xtick.labelsize":   9,
        "ytick.labelsize":   9,
    })

_apply_style()


def _save(fig: plt.Figure, name: str, show: bool = False) -> Path:
    p = OUT_DIR / f"{name}.png"
    fig.savefig(p, dpi=150, bbox_inches="tight")
    log.info("Saved → %s", p)
    if show:
        plt.show()
    plt.close(fig)
    return p


# ── 1. Revenue Time-Series with Moving Averages ───────────────────────────────
def plot_revenue_timeseries(
    daily_ma: pd.DataFrame,
    show: bool = False,
) -> Path:
    """Daily revenue with 7-day, 30-day, and 90-day moving averages."""
    fig, ax = plt.subplots(figsize=(14, 5))

    ax.fill_between(daily_ma["date"], daily_ma["daily_revenue"],
                    alpha=0.15, color=PALETTE["primary"], label="_nolegend_")
    ax.plot(daily_ma["date"], daily_ma["daily_revenue"],
            color=PALETTE["primary"], alpha=0.4, linewidth=0.7, label="Daily")
    ax.plot(daily_ma["date"], daily_ma["daily_revenue_ma7"],
            color=PALETTE["warning"],   linewidth=1.4, label="7-day MA")
    ax.plot(daily_ma["date"], daily_ma["daily_revenue_ma30"],
            color=PALETTE["secondary"], linewidth=1.8, label="30-day MA")
    ax.plot(daily_ma["date"], daily_ma["daily_revenue_ma90"],
            color=PALETTE["danger"],    linewidth=2.2, label="90-day MA", linestyle="--")

    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.set_title("Daily Revenue with Moving Averages (7 / 30 / 90 day)")
    ax.set_xlabel("Date")
    ax.set_ylabel("Revenue")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    return _save(fig, "01_revenue_timeseries", show)


# ── 2. Category × Region Heatmap ─────────────────────────────────────────────
def plot_category_region_heatmap(
    cat_region: pd.DataFrame,
    metric: str = "revenue",
    show: bool = False,
) -> Path:
    """Pivot heatmap: categories vs regions coloured by revenue or margin."""
    pivot = cat_region.pivot(index="category", columns="region", values=metric)
    pivot = pivot.reindex(sorted(pivot.index), axis=0)

    fig, ax = plt.subplots(figsize=(10, 6))
    fmt = ".1f" if "margin" in metric else ",.0f"
    cmap = "YlOrRd" if metric == "revenue" else "RdYlGn"

    sns.heatmap(
        pivot, annot=True, fmt=fmt, cmap=cmap,
        linewidths=0.5, linecolor="#E5E7EB",
        ax=ax, cbar_kws={"shrink": 0.8},
    )
    label = "Revenue ($)" if metric == "revenue" else "Profit Margin (%)"
    ax.set_title(f"Category × Region — {label}")
    ax.set_xlabel("Region")
    ax.set_ylabel("Category")
    ax.tick_params(axis="x", rotation=0)
    ax.tick_params(axis="y", rotation=0)
    fig.tight_layout()
    return _save(fig, f"02_heatmap_{metric}", show)


# ── 3. Monthly Revenue Trend by Category ─────────────────────────────────────
def plot_monthly_category_trend(
    monthly: pd.DataFrame,
    show: bool = False,
) -> Path:
    agg = (
        monthly.groupby(["year_month", "category"], as_index=False)["revenue"].sum()
    )
    agg["year_month_dt"] = pd.to_datetime(agg["year_month"])
    agg = agg.sort_values("year_month_dt")

    fig, ax = plt.subplots(figsize=(14, 6))
    for (cat, grp), color in zip(agg.groupby("category"), CATEGORY_COLORS):
        ax.plot(grp["year_month_dt"], grp["revenue"], marker="o", markersize=3,
                linewidth=1.8, label=cat, color=color)

    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x/1e3:.0f}K"))
    ax.set_title("Monthly Revenue Trend by Category")
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue")
    ax.legend(loc="upper left", frameon=False, fontsize=9, ncol=2)
    fig.tight_layout()
    return _save(fig, "03_monthly_category_trend", show)


# ── 4. Seasonality Index Bar Chart ────────────────────────────────────────────
def plot_seasonality_index(
    season_idx: pd.DataFrame,
    show: bool = False,
) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = [PALETTE["accent"] if v >= 1 else PALETTE["danger"]
              for v in season_idx["seasonality_index"]]

    bars = ax.bar(season_idx["month_name"], season_idx["seasonality_index"],
                  color=colors, edgecolor="white", linewidth=0.5)
    ax.axhline(1.0, color="black", linewidth=1.2, linestyle="--", label="Baseline (1.0)")

    for bar, val in zip(bars, season_idx["seasonality_index"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                f"{val:.2f}", ha="center", va="bottom", fontsize=8)

    ax.set_title("Seasonal Revenue Index by Month")
    ax.set_xlabel("Month")
    ax.set_ylabel("Index (1.0 = average)")
    ax.legend(frameon=False, fontsize=9)
    ax.set_ylim(0, season_idx["seasonality_index"].max() * 1.15)
    fig.tight_layout()
    return _save(fig, "04_seasonality_index", show)


# ── 5. Top Products — Revenue vs Margin Scatter ───────────────────────────────
def plot_top_products_scatter(
    product_scored: pd.DataFrame,
    top_n: int = 36,
    show: bool = False,
) -> Path:
    df = product_scored.nlargest(top_n, "revenue").copy()
    cat_list = sorted(df["category"].unique())
    cat_color = {c: CATEGORY_COLORS[i] for i, c in enumerate(cat_list)}

    fig, ax = plt.subplots(figsize=(11, 7))
    for cat, grp in df.groupby("category"):
        ax.scatter(grp["revenue"], grp["profit_margin_pct"],
                   s=grp["units_sold"] / grp["units_sold"].max() * 400,
                   c=[cat_color[cat]], label=cat, alpha=0.8, edgecolors="white")

    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x/1e3:.0f}K"))
    ax.set_title("Product Revenue vs Profit Margin (bubble = units sold)")
    ax.set_xlabel("Total Revenue")
    ax.set_ylabel("Profit Margin (%)")
    ax.legend(title="Category", frameon=False, fontsize=9, title_fontsize=9)
    fig.tight_layout()
    return _save(fig, "05_product_scatter", show)


# ── 6. YoY Growth Heatmap ────────────────────────────────────────────────────
def plot_yoy_growth_heatmap(
    yoy: pd.DataFrame,
    show: bool = False,
) -> Path:
    pivot = yoy.dropna(subset=["yoy_growth_pct"]).pivot(
        index="region", columns="month", values="yoy_growth_pct"
    )
    month_labels = {1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",
                    7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec"}
    pivot.columns = [month_labels[m] for m in pivot.columns]

    fig, ax = plt.subplots(figsize=(13, 5))
    sns.heatmap(
        pivot, annot=True, fmt=".1f", cmap="RdYlGn",
        center=0, linewidths=0.4, linecolor="#E5E7EB", ax=ax,
        cbar_kws={"label": "YoY Growth (%)", "shrink": 0.8},
    )
    ax.set_title("Year-over-Year Revenue Growth (%) by Region and Month")
    ax.set_xlabel("Month")
    ax.set_ylabel("Region")
    ax.tick_params(axis="x", rotation=0)
    ax.tick_params(axis="y", rotation=0)
    fig.tight_layout()
    return _save(fig, "06_yoy_growth_heatmap", show)


# ── 7. Profit Margin Tier Distribution ───────────────────────────────────────
def plot_margin_tier_distribution(
    monthly_scored: pd.DataFrame,
    show: bool = False,
) -> Path:
    counts = monthly_scored["margin_tier"].value_counts().reindex(["Star","High","Medium","Low"])
    tier_colors = {"Star": PALETTE["accent"], "High": PALETTE["primary"],
                   "Medium": PALETTE["warning"], "Low": PALETTE["danger"]}

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.barh(counts.index, counts.values,
                   color=[tier_colors[t] for t in counts.index],
                   edgecolor="white")
    for bar, val in zip(bars, counts.values):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                str(val), va="center", fontsize=10)
    ax.set_title("Profit Margin Tier Distribution (Monthly Records)")
    ax.set_xlabel("Count")
    ax.set_ylabel("Margin Tier")
    ax.invert_yaxis()
    fig.tight_layout()
    return _save(fig, "07_margin_tier_dist", show)


# ── Run all ───────────────────────────────────────────────────────────────────
def generate_all_plots(features: dict, monthly: pd.DataFrame, cat_region: pd.DataFrame,
                       show: bool = False) -> list[Path]:
    paths = []
    paths.append(plot_revenue_timeseries(features["daily_ma"], show))
    paths.append(plot_category_region_heatmap(cat_region, "revenue", show))
    paths.append(plot_category_region_heatmap(cat_region, "profit_margin_pct", show))
    paths.append(plot_monthly_category_trend(monthly, show))
    paths.append(plot_seasonality_index(features["seasonality_index"], show))
    paths.append(plot_top_products_scatter(features["product_scored"], show))
    paths.append(plot_yoy_growth_heatmap(features["yoy_growth"], show))
    paths.append(plot_margin_tier_distribution(features["monthly_scored"], show))
    log.info("Generated %d plots → %s", len(paths), OUT_DIR)
    return paths
