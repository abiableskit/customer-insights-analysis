"""Build and execute notebooks/customer_analysis.ipynb.

The notebook is generated from this script so it stays reviewable in git
and can be re-run end to end in CI:

    python notebooks/build_notebook.py
"""

from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).resolve().parent
OUT = HERE / "customer_analysis.ipynb"

md = new_markdown_cell
code = new_code_cell

cells = [
    md(
        """# Lumen Home: customer and marketing analysis

**Lumen Home** is an online homewares store (a fictional company with synthetic data). Leadership asked four questions ahead of 2026 planning:

1. **How is the business growing**, and how much of it comes from repeat customers?
2. **Which marketing channels bring in the most valuable customers?**
3. **Who are our best customers**, and how many are we losing?
4. **Should we roll out free shipping over $50**, based on September's A/B test?

All numbers come from SQL queries in [`../sql`](../sql) run on DuckDB; statistics helpers live in [`../analysis/stats.py`](../analysis/stats.py) and are unit tested.

> **Summary of recommendations** (details in each section)
> - Roll out free shipping over $50: conversion **+23%**, net revenue per session **+26%** after shipping costs.
> - Shift budget from paid social toward referral and email: those customers are worth **3–3.6×** more.
> - Run a win-back campaign for **1,052 "At risk"** customers who generated 16% of revenue.
> - Investigate Furniture refunds (**10%**, 2–5× other categories) on our largest category."""
    ),
    code(
        """%matplotlib inline
import sys
from pathlib import Path

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))

import pandas as pd
from IPython.display import display

from analysis import charts, db, stats

pd.set_option("display.float_format", "{:,.2f}".format)
con = db.connect(ROOT / "data")
for table in db.TABLES:
    print(f"{table:>17}: {con.execute(f'SELECT count(*) FROM {table}').fetchone()[0]:>6,} rows")"""
    ),
    md("## 1. Growth: revenue and repeat customers\n\nQuery: [`01_monthly_kpis.sql`](../sql/01_monthly_kpis.sql)"),
    code(
        """monthly = db.query(con, "01_monthly_kpis")
monthly["month"] = pd.to_datetime(monthly["month"])
yearly = monthly.groupby(monthly["month"].dt.year).agg(
    revenue=("revenue", "sum"), orders=("orders", "sum"), returning_revenue=("returning_revenue", "sum")
)
yearly["avg_order_value"] = yearly["revenue"] / yearly["orders"]
yearly["returning_share_pct"] = 100 * yearly["returning_revenue"] / yearly["revenue"]
display(yearly)
print(f"Revenue growth: {yearly['revenue'].pct_change().iloc[-1]:.1%}")
fig = charts.revenue_trend(monthly)
charts.save(fig, "01_revenue_trend");"""
    ),
    md(
        """**Findings**
- Revenue grew **70%** year on year, from \\$445K to \\$757K, with a strong November–December peak each year.
- Growth comes from **more orders, not bigger baskets**: average order value is flat at about \\$72.
- Repeat customers now bring in **more than half** of revenue (54% in 2025, up from 38%), so retention matters as much as acquisition."""
    ),
    md(
        "## 2. Marketing channels: which bring in valuable customers?\n\n"
        "Query: [`02_channel_performance.sql`](../sql/02_channel_performance.sql). "
        "Only customers who joined in 2024 are compared, so everyone has had at least 12 months to buy again."
    ),
    code(
        """channels = db.query(con, "02_channel_performance")
display(channels)
fig = charts.channel_performance(channels)
charts.save(fig, "02_channel_performance");"""
    ),
    md(
        """**Findings**
- **Referral** customers are worth **\\$270** each in their first year or more, **3.6×** a paid-social customer (\\$74). Email (\\$219) and organic (\\$181) are also strong.
- **Paid social** customers rarely come back: only **21%** buy twice, against 58% for referrals.

**Recommendation:** compare these values with each channel's cost per acquisition. Unless paid social costs well under \\$74 per customer, move budget toward a referral programme and email capture."""
    ),
    md("## 3. Retention: do new customers come back?\n\nQuery: [`03_cohort_retention.sql`](../sql/03_cohort_retention.sql)"),
    code(
        """cohorts = db.query(con, "03_cohort_retention")
overall = (
    cohorts.groupby("months_since_first")[["active_customers", "cohort_size"]].sum()
    .assign(retention_pct=lambda d: 100 * d.active_customers / d.cohort_size)
    .loc[1:12, "retention_pct"]
)
display(overall.to_frame().T)
fig = charts.cohort_heatmap(cohorts[pd.to_datetime(cohorts["cohort_month"]) < "2025-01-01"])
charts.save(fig, "03_cohort_retention");"""
    ),
    md(
        """**Findings**
- About **16.5%** of new customers buy again the next month. This drops to roughly **5%** a month by month 8 and then stays steady: a loyal core keeps buying.
- The holiday cohorts (Nov–Dec 2024) are the largest, which makes the weeks after the holidays the best time for a second-purchase campaign."""
    ),
    md(
        "## 4. Customer segments (RFM)\n\n"
        "Query: [`04_rfm_segments.sql`](../sql/04_rfm_segments.sql). Every customer is scored 1–5 on how **R**ecently they bought, "
        "how **F**requently, and how much they spent (**M**onetary), then placed in a named segment."
    ),
    code(
        """rfm = db.query(con, "04_rfm_segments")
segments = rfm.groupby("segment").agg(
    customers=("customer_id", "size"),
    revenue=("monetary", "sum"),
    avg_days_since_last_order=("recency_days", "mean"),
    avg_orders=("frequency", "mean"),
)
segments["customer_share_pct"] = 100 * segments["customers"] / segments["customers"].sum()
segments["revenue_share_pct"] = 100 * segments["revenue"] / segments["revenue"].sum()
segments = segments.sort_values("revenue", ascending=False).reset_index()
display(segments)
print(f"Top 20% of customers bring in {stats.top_share(rfm['monetary']):.0%} of revenue")
fig = charts.segment_summary(segments)
charts.save(fig, "04_rfm_segments");"""
    ),
    md(
        """**Findings**
- **Champions** are 11% of customers but **31%** of revenue. Overall, the top 20% of customers bring in **59%** of revenue.
- **At risk:** 1,052 customers who used to buy regularly (2.6 orders on average) have not ordered for over a year. They generated **16%** of lifetime revenue.
- **Lost** one-time buyers are the largest group (28% of customers) but only 14% of revenue.

**Recommendation:** send a targeted win-back offer to *At risk* customers before *Lost* ones; they have shown they like the brand. Reward Champions with early access rather than discounts, which protects margin."""
    ),
    md(
        "## 5. Category mix and refunds\n\nQuery: [`06_category_mix.sql`](../sql/06_category_mix.sql)"
    ),
    code(
        """categories = db.query(con, "06_category_mix")
display(categories)"""
    ),
    md(
        """**Findings**
- **Furniture** is the largest category (**36%** of revenue) but has a **10.1%** refund rate, 2–5× every other category.
- Every category grew 63–81%, so there is no weak category to cut.

**Recommendation:** look into Furniture refund reasons (damage in transit? product not matching photos?). Halving the refund rate would recover roughly \\$15K a year at current volumes."""
    ),
    md(
        """## 6. A/B test: free shipping on orders over \\$50

In September 2025, visitors were randomly split: **control** paid a flat \\$4.95 shipping fee; **treatment** got free shipping on orders of \\$50 or more.
Primary metric: **conversion rate**. Guardrail: **net revenue per session**, after we absorb the shipping cost (assumed \\$4.95 per order).

Query: [`05_ab_test_summary.sql`](../sql/05_ab_test_summary.sql)"""
    ),
    code(
        """display(db.query(con, "05_ab_test_summary"))

sessions = con.execute("SELECT * FROM ab_test_sessions").df()
control = sessions[sessions["variant"] == "control"]
treatment = sessions[sessions["variant"] == "treatment"]
net = lambda d: d["revenue"] + d["shipping_fee"] - 4.95 * d["converted"]

results = {
    "Conversion rate": stats.two_proportion_ztest(
        control["converted"].sum(), len(control), treatment["converted"].sum(), len(treatment)
    ),
    "Revenue per session": stats.welch_ttest(control["revenue"], treatment["revenue"]),
    "Net revenue per session": stats.welch_ttest(net(control), net(treatment)),
    "Average order value": stats.welch_ttest(
        control.loc[control["converted"] == 1, "revenue"], treatment.loc[treatment["converted"] == 1, "revenue"]
    ),
}
fmt = lambda name, v: f"{v:.2%}" if name == "Conversion rate" else f"${v:,.2f}"
summary = pd.DataFrame(
    {
        name: {
            "control": fmt(name, r.control),
            "treatment": fmt(name, r.treatment),
            "lift": f"{r.relative_lift:+.1%}",
            "95% CI of difference": f"[{fmt(name, r.ci_low)}, {fmt(name, r.ci_high)}]",
            "p-value": f"{r.p_value:.5f}",
            "significant": r.significant,
        }
        for name, r in results.items()
    }
).T
display(summary)

needed = stats.sample_size_per_group(control["converted"].mean(), 0.15)
print(f"Sessions per group needed to detect a 15% lift with 80% power: {needed:,} (we had about {len(control):,})")
fig = charts.ab_test(results["Conversion rate"], results["Revenue per session"])
charts.save(fig, "05_ab_test");"""
    ),
    md(
        """**Findings**
- Conversion rose from **3.07% to 3.78%** (**+23%**, p < 0.001; 95% CI +0.36 to +1.07 percentage points).
- Even after absorbing shipping on the 65% of treatment orders over \\$50, **net revenue per session rose 26%** (p < 0.001).
- Average order value also rose by about \\$4.60 (p = 0.04): some customers added items to reach the \\$50 threshold.
- **Caveat on power:** detecting a 15% lift reliably needs about 23,600 sessions per group and we had about 20,000. Significant results from tests near their power limit tend to *overstate* the effect, so the true lift may be below 23%. Even the lower end of the confidence interval (**+12%**) justifies the rollout.

**Recommendation: roll out free shipping over \\$50.** At current traffic this is worth an estimated **+\\$0.54 net revenue per session**. Keep monitoring margin, since product costs on the extra orders are not in this dataset."""
    ),
    md(
        """## Limitations and next steps
- The data is synthetic, so the patterns are illustrative. The methods carry over to real data unchanged.
- Channel comparison uses revenue, not profit; adding acquisition cost per channel would give true customer ROI.
- The A/B test ran for four weeks in September; a novelty effect or seasonality could change the size of the lift. A holdout group after rollout would confirm it."""
    ),
]

nb = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})


def main() -> None:
    NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
    nbformat.write(nb, OUT)
    print(f"Wrote {OUT.relative_to(HERE.parent)} with {len(nb.cells)} cells")


if __name__ == "__main__":
    main()
