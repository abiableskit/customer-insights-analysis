"""Charts for the case study, in one consistent style.

Every function takes a DataFrame from one of the SQL queries and returns a
matplotlib Figure, so the notebook stays short and the charts look alike.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

if "ipykernel" not in sys.modules:
    matplotlib.use("Agg")  # scripts and CI: render to files without a display

import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

FIGURES_DIR = Path(__file__).resolve().parents[1] / "reports" / "figures"

PRIMARY = "#2a6f97"
ACCENT = "#e07a5f"
MUTED = "#a0aec0"
TEXT = "#2d3748"

plt.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": MUTED,
        "axes.labelcolor": TEXT,
        "xtick.color": TEXT,
        "ytick.color": TEXT,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.grid.axis": "y",
        "grid.color": "#e2e8f0",
        "legend.frameon": False,
    }
)

money = mticker.FuncFormatter(lambda v, _: f"${v / 1000:,.0f}K" if abs(v) >= 1000 else f"${v:,.0f}")


def save(fig: plt.Figure, name: str) -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURES_DIR / f"{name}.png"
    fig.savefig(path)
    return path


def revenue_trend(monthly: pd.DataFrame) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(10, 4.2))
    months = pd.to_datetime(monthly["month"])
    new_rev = monthly["revenue"] - monthly["returning_revenue"]
    ax.bar(months, new_rev, width=20, color=MUTED, label="First orders")
    ax.bar(months, monthly["returning_revenue"], width=20, bottom=new_rev, color=PRIMARY, label="Repeat orders")
    ax.yaxis.set_major_formatter(money)
    ax.set_title("Monthly revenue: growing, with a holiday peak each year")
    ax.legend(loc="upper left")
    fig.autofmt_xdate()
    return fig


def channel_performance(channels: pd.DataFrame) -> plt.Figure:
    df = channels.sort_values("revenue_per_customer")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    colors = [ACCENT if c == "paid_social" else PRIMARY for c in df["channel"]]
    labels = df["channel"].str.replace("_", " ").str.capitalize()
    ax1.barh(labels, df["revenue_per_customer"], color=colors)
    ax1.xaxis.set_major_formatter(money)
    ax1.set_title("Revenue per customer")
    ax2.barh(labels, df["repeat_rate_pct"], color=colors)
    ax2.xaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax2.set_title("Bought more than once")
    for ax in (ax1, ax2):
        ax.grid(axis="x", color="#e2e8f0")
        ax.grid(axis="y", visible=False)
    fig.suptitle("Customer value by acquisition channel (2024 sign-ups, 12+ months of history)", x=0.01, ha="left", color=TEXT)
    fig.tight_layout()
    return fig


def cohort_heatmap(cohorts: pd.DataFrame, max_months: int = 12) -> plt.Figure:
    table = cohorts[cohorts["months_since_first"].between(1, max_months)].pivot(
        index="cohort_month", columns="months_since_first", values="retention_pct"
    )
    table.index = pd.to_datetime(table.index).strftime("%b %Y")
    fig, ax = plt.subplots(figsize=(10, 6.5))
    im = ax.imshow(table.values, cmap="Blues", aspect="auto", vmin=0)
    ax.set_xticks(range(table.shape[1]), table.columns)
    ax.set_yticks(range(table.shape[0]), table.index)
    ax.set_xlabel("Months after first purchase")
    ax.grid(False)
    vmax = np.nanmax(table.values)
    for (i, j), v in np.ndenumerate(table.values):
        if not np.isnan(v):
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7, color="white" if v > vmax * 0.6 else TEXT)
    fig.colorbar(im, ax=ax, label="% of cohort buying again", shrink=0.8)
    ax.set_title("Cohort retention: % of each month's new customers who buy again")
    return fig


def segment_summary(segments: pd.DataFrame) -> plt.Figure:
    df = segments.sort_values("revenue_share_pct")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    y = np.arange(len(df))
    ax.barh(y - 0.2, df["customer_share_pct"], height=0.4, color=MUTED, label="% of customers")
    ax.barh(y + 0.2, df["revenue_share_pct"], height=0.4, color=PRIMARY, label="% of revenue")
    ax.set_yticks(y, df["segment"])
    ax.xaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax.grid(axis="x", color="#e2e8f0")
    ax.grid(axis="y", visible=False)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="lower right")
    ax.set_title("RFM segments: a small group of customers drives a large share of revenue")
    return fig


def ab_test(conversion, revenue_per_session) -> plt.Figure:
    """Point estimates with 95% confidence intervals for the two key test metrics."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    items = [
        (axes[0], conversion, 100, "Conversion rate", mticker.PercentFormatter(decimals=1)),
        (axes[1], revenue_per_session, 1, "Revenue per session", mticker.FormatStrFormatter("$%.2f")),
    ]
    for ax, r, scale, title, fmt in items:
        values = [r.control * scale, r.treatment * scale]
        ax.bar(["Control\n$4.95 shipping", "Treatment\nfree over $50"], values, color=[MUTED, PRIMARY], width=0.55)
        ax.yaxis.set_major_formatter(fmt)
        sign = "+" if r.difference >= 0 else ""
        verdict = "significant" if r.significant else "not significant"
        p_text = "p < 0.001" if r.p_value < 0.001 else f"p = {r.p_value:.3f}"
        ax.set_title(f"{title}: {sign}{r.relative_lift:.1%} ({verdict}, {p_text})", fontsize=11)
        ax.set_ylim(0, max(values) * 1.25)
        for x, v in enumerate(values):
            ax.text(x, v, f"{v:.2f}%" if scale == 100 else f"${v:.2f}", ha="center", va="bottom")
    fig.suptitle("Free-shipping A/B test, September 2025 (40,000 sessions)", x=0.01, ha="left", color=TEXT)
    fig.tight_layout()
    return fig
