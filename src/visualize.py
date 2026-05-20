"""
visualize.py  –  EDA visualizations.
Generates Matplotlib/Seaborn figures saved to outputs/.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── Style ─────────────────────────────────────────────────────────────────────
PALETTE   = ["#2563EB", "#16A34A", "#DC2626", "#D97706", "#7C3AED", "#0891B2"]
GREY_DARK = "#1E293B"
GREY_MID  = "#64748B"
BG        = "#F8FAFC"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor":   BG,
    "axes.edgecolor":   GREY_MID,
    "axes.labelcolor":  GREY_DARK,
    "text.color":       GREY_DARK,
    "xtick.color":      GREY_MID,
    "ytick.color":      GREY_MID,
    "grid.color":       "#E2E8F0",
    "grid.linestyle":   "--",
    "grid.alpha":       0.7,
    "font.family":      "sans-serif",
})

fmt_m = mticker.FuncFormatter(lambda x, _: f"${x/1e6:.1f}M")
fmt_k = mticker.FuncFormatter(lambda x, _: f"${x/1e3:.0f}K")


def save(fig: plt.Figure, name: str) -> Path:
    path = OUTPUT_DIR / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"[viz] saved → {path.name}")
    return path


# ── 1. Time-Series Revenue with Moving Averages ───────────────────────────────

def plot_revenue_timeseries(daily: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(14, 5))

    ax.fill_between(daily["date"], daily["revenue"], alpha=0.15, color=PALETTE[0])
    ax.plot(daily["date"], daily["revenue"],       lw=0.8, color=PALETTE[0], alpha=0.5, label="Daily Revenue")
    ax.plot(daily["date"], daily["revenue_ma_7d"], lw=1.5, color=PALETTE[1], label="7-Day MA")
    ax.plot(daily["date"], daily["revenue_ma_30d"],lw=2.0, color=PALETTE[2], label="30-Day MA")
    ax.plot(daily["date"], daily["revenue_ma_90d"],lw=2.5, color=PALETTE[3], label="90-Day MA", linestyle="--")

    ax.yaxis.set_major_formatter(fmt_k)
    ax.set_title("Daily Revenue with Moving Averages", fontsize=16, fontweight="bold", pad=14)
    ax.set_xlabel("Date")
    ax.set_ylabel("Revenue")
    ax.legend(framealpha=0.9, fontsize=9)
    ax.grid(True, axis="y")
    fig.tight_layout()
    return save(fig, "01_revenue_timeseries.png")


# ── 2. Seasonal Heatmap (Month × Category) ───────────────────────────────────

def plot_seasonal_heatmap(transactions: pd.DataFrame) -> Path:
    pivot = (
        transactions.groupby(["month", "category"])["revenue"]
        .sum()
        .unstack("category")
        .fillna(0)
    )
    pivot.index = [
        ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][m-1]
        for m in pivot.index
    ]

    fig, ax = plt.subplots(figsize=(13, 6))
    sns.heatmap(
        pivot / 1e6,
        ax=ax,
        cmap="Blues",
        annot=True, fmt=".1f",
        linewidths=0.5,
        cbar_kws={"label": "Revenue ($M)"},
        annot_kws={"size": 8},
    )
    ax.set_title("Revenue Heatmap – Month × Category ($M)", fontsize=15, fontweight="bold", pad=12)
    ax.set_xlabel("Category")
    ax.set_ylabel("Month")
    plt.xticks(rotation=25, ha="right")
    fig.tight_layout()
    return save(fig, "02_seasonal_heatmap.png")


# ── 3. Category Bar Chart ─────────────────────────────────────────────────────

def plot_category_performance(cat_df: pd.DataFrame) -> Path:
    cat_df = cat_df.sort_values("total_revenue", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # Revenue
    bars = axes[0].barh(cat_df["category"], cat_df["total_revenue"] / 1e6,
                        color=PALETTE[:len(cat_df)])
    axes[0].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:.0f}M"))
    axes[0].set_title("Total Revenue by Category", fontweight="bold")
    axes[0].set_xlabel("Revenue ($M)")
    axes[0].bar_label(bars, fmt="$%.1fM", padding=4, fontsize=8)

    # Profit Margin
    bars2 = axes[1].barh(cat_df["category"], cat_df["profit_margin_pct"],
                         color=PALETTE[:len(cat_df)])
    axes[1].set_title("Profit Margin % by Category", fontweight="bold")
    axes[1].set_xlabel("Margin (%)")
    axes[1].bar_label(bars2, fmt="%.1f%%", padding=4, fontsize=8)

    for ax in axes:
        ax.grid(True, axis="x")
        ax.set_axisbelow(True)

    fig.suptitle("Category Performance Overview", fontsize=16, fontweight="bold", y=1.02)
    fig.tight_layout()
    return save(fig, "03_category_performance.png")


# ── 4. Region × Quarter Revenue ──────────────────────────────────────────────

def plot_region_quarter(transactions: pd.DataFrame) -> Path:
    rq = (
        transactions.groupby(["region", "quarter"])["revenue"]
        .sum()
        .reset_index()
    )
    rq["quarter_label"] = "Q" + rq["quarter"].astype(str)

    pivot = rq.pivot(index="region", columns="quarter_label", values="revenue").fillna(0)
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    pivot = pivot.reindex(columns=[q for q in quarters if q in pivot.columns])

    x      = np.arange(len(pivot.index))
    width  = 0.20
    fig, ax = plt.subplots(figsize=(12, 5))

    for i, (col, color) in enumerate(zip(pivot.columns, PALETTE)):
        ax.bar(x + i * width, pivot[col] / 1e6, width, label=col, color=color)

    ax.set_xticks(x + width * 1.5)
    ax.set_xticklabels(pivot.index, fontsize=11)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:.0f}M"))
    ax.set_title("Revenue by Region & Quarter", fontsize=15, fontweight="bold")
    ax.set_ylabel("Revenue ($M)")
    ax.legend(title="Quarter", framealpha=0.9)
    ax.grid(True, axis="y")
    ax.set_axisbelow(True)
    fig.tight_layout()
    return save(fig, "04_region_quarter.png")


# ── 5. Channel Performance ────────────────────────────────────────────────────

def plot_channel_performance(channel_df: pd.DataFrame) -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    for ax, col, title, color in zip(
        axes,
        ["total_revenue", "avg_revenue", "return_rate_pct"],
        ["Total Revenue", "Avg Order Value", "Return Rate (%)"],
        PALETTE,
    ):
        vals = channel_df.set_index("channel")[col].sort_values(ascending=False)
        bars = ax.bar(vals.index, vals.values, color=color, alpha=0.85)
        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Channel")
        if col == "total_revenue":
            ax.yaxis.set_major_formatter(fmt_m)
        elif col == "avg_revenue":
            ax.yaxis.set_major_formatter(fmt_k)
        ax.bar_label(bars,
                     labels=[f"${v/1e6:.1f}M" if col=="total_revenue"
                             else f"${v:.0f}" if col=="avg_revenue"
                             else f"{v:.1f}%" for v in vals.values],
                     padding=3, fontsize=8)
        ax.grid(True, axis="y")
        ax.set_axisbelow(True)

    fig.suptitle("Sales Channel Effectiveness", fontsize=15, fontweight="bold", y=1.02)
    fig.tight_layout()
    return save(fig, "05_channel_performance.png")


# ── 6. RFM Distribution ───────────────────────────────────────────────────────

def plot_rfm_distribution(rfm: pd.DataFrame) -> Path:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))

    for ax, col, title, color in zip(
        axes,
        ["recency_days", "frequency", "monetary"],
        ["Recency (days since last purchase)", "Purchase Frequency", "Total Spend ($)"],
        PALETTE,
    ):
        ax.hist(rfm[col], bins=40, color=color, alpha=0.8, edgecolor="white")
        ax.axvline(rfm[col].median(), color=GREY_DARK, linestyle="--", lw=1.5,
                   label=f"Median: {rfm[col].median():.0f}")
        ax.set_title(title, fontweight="bold", fontsize=10)
        ax.legend(fontsize=8)
        ax.grid(True, axis="y")

    fig.suptitle("Customer RFM Distribution", fontsize=15, fontweight="bold", y=1.02)
    fig.tight_layout()
    return save(fig, "06_rfm_distribution.png")


# ── Master runner ─────────────────────────────────────────────────────────────

def run_all_plots(tables: dict) -> list[Path]:
    txn  = tables["transactions"]
    daily = tables["daily_series"]
    cat   = tables["category_performance"]
    chan  = tables["channel_effectiveness"]
    rfm   = tables["customer_rfm"]

    paths = [
        plot_revenue_timeseries(daily),
        plot_seasonal_heatmap(txn),
        plot_category_performance(cat),
        plot_region_quarter(txn),
        plot_channel_performance(chan),
        plot_rfm_distribution(rfm),
    ]
    print(f"\n[viz] ✓ {len(paths)} charts saved to outputs/")
    return paths
