# 🛋️ Lumen Home: Customer & Marketing Analysis

An end-to-end **data analyst case study**: SQL analysis, customer segmentation, cohort retention and an A/B test, ending in business recommendations.

**Lumen Home** is a fictional online homewares store with 9,000 customers, 17,000 orders and a 40,000-session A/B test. Before 2026 planning, leadership asked four questions. This project answers them.

![SQL](https://img.shields.io/badge/SQL-DuckDB-FFF000) ![Python](https://img.shields.io/badge/python-pandas%20·%20SciPy-blue) ![Jupyter](https://img.shields.io/badge/Jupyter-notebook-F37626)

📓 **[Read the full analysis notebook →](notebooks/customer_analysis.ipynb)**

---

## Executive summary

| Question | Answer | Recommendation |
|---|---|---|
| How is the business growing? | Revenue **+70%** year on year (\$445K → \$757K). Growth comes from more orders, not bigger baskets. Repeat customers now bring in **54%** of revenue. | Treat retention as a growth lever, not just acquisition. |
| Which channels bring valuable customers? | Referral customers are worth **\$270** each, **3.6×** paid social (\$74). Only **21%** of paid-social customers buy twice. | Move budget from paid social to a referral programme and email. |
| Who are our best customers? | The top **20%** of customers bring in **59%** of revenue. **1,052 "At risk"** former regulars generated 16% of revenue but haven't ordered in over a year. | Win-back campaign for At-risk customers; early access (not discounts) for Champions. |
| Should we offer free shipping over \$50? | Conversion **+23%** (3.07% → 3.78%, p < 0.001). Net revenue per session **+26%** even after absorbing shipping costs. | **Roll it out**, and keep a small holdout group to confirm the lift. |

A further finding: **Furniture** is the largest category (36% of revenue) but has a **10%** refund rate, 2–5× other categories. Halving that would recover about \$15K a year.

## Highlights

**Marketing channels: customer value varies 3.6×**
![Channel performance](reports/figures/02_channel_performance.png)

**A/B test: free shipping over $50 lifts conversion and revenue**
![A/B test results](reports/figures/05_ab_test.png)

**Cohort retention**
![Cohort retention](reports/figures/03_cohort_retention.png)

More charts: [revenue trend](reports/figures/01_revenue_trend.png) · [RFM segments](reports/figures/04_rfm_segments.png)

## Methods

| Analysis | How | File |
|---|---|---|
| Monthly KPIs | Revenue, orders, AOV; new vs returning split with `row_number()` window functions | [`01_monthly_kpis.sql`](sql/01_monthly_kpis.sql) |
| Channel performance | Revenue per customer and repeat rate, comparing only customers with 12+ months of history (a fair comparison) | [`02_channel_performance.sql`](sql/02_channel_performance.sql) |
| Cohort retention | Customers grouped by first-purchase month and tracked month by month | [`03_cohort_retention.sql`](sql/03_cohort_retention.sql) |
| RFM segmentation | Recency/monetary quintiles with `ntile()`, frequency bands, rule-based segments | [`04_rfm_segments.sql`](sql/04_rfm_segments.sql) |
| A/B test | Two-proportion z-test (conversion), Welch's t-test (revenue), confidence intervals, a power check, and a net-of-shipping-cost guardrail metric | [`05_ab_test_summary.sql`](sql/05_ab_test_summary.sql), [`stats.py`](analysis/stats.py) |
| Category mix | Year-on-year growth, revenue share and refund rate | [`06_category_mix.sql`](sql/06_category_mix.sql) |

**Analytical choices worth noting**
- **Refunded orders are excluded** from revenue everywhere, but still counted in the refund-rate analysis.
- **Channel comparison only uses 2024 sign-ups.** Including recent customers would unfairly penalise channels that grew recently.
- **Net revenue per session** is the A/B test's guardrail metric: higher conversion means nothing if shipping costs eat the gain.
- **The test was slightly under-powered** (about 20K sessions per group vs about 23.6K needed for a 15% lift). Results from such tests tend to overstate the effect, so the recommendation rests on the lower end of the confidence interval (+12%).

## Run it yourself
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m analysis.generate          # recreate data/*.csv (fixed seed, identical every time)
pytest                               # 14 tests: SQL logic, statistics, data generator
python notebooks/build_notebook.py   # re-run the notebook and refresh the charts
```
Or open `notebooks/customer_analysis.ipynb` in Jupyter or VS Code and run it cell by cell.

## Project structure
```
sql/                 the six analysis queries (DuckDB SQL)
analysis/
  db.py              loads the CSVs into DuckDB and runs the queries
  stats.py           z-test, Welch's t-test, sample size, Pareto share
  charts.py          consistent matplotlib charts
  generate.py        builds the synthetic dataset
notebooks/           the analysis notebook (and the script that builds it)
reports/figures/     exported charts
data/                customers.csv, orders.csv, ab_test_sessions.csv
tests/               SQL tested on small hand-made datasets; stats checked against hand calculations
```

## Data
The data is **synthetic**: generated by [`analysis/generate.py`](analysis/generate.py) with realistic patterns (growth, holiday peaks, channel differences, discounts, refunds). The methods carry over to real data unchanged. Columns:
- `customers.csv`: customer_id, signup_date, acquisition_channel, region
- `orders.csv`: order_id, customer_id, order_date, category, gross_revenue, discount_pct, net_revenue, status
- `ab_test_sessions.csv`: session_id, session_date, variant, converted, revenue, shipping_fee

## Possible next steps
- Add marketing spend per channel to calculate customer acquisition cost (CAC) and LTV:CAC
- Build a churn-prediction model on the RFM features
- Rebuild the summary as a Power BI or Tableau dashboard
- Run the same SQL on a real public dataset, such as the Online Retail II dataset from the UCI repository
