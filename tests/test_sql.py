"""Check each SQL query on a tiny dataset where the right answer is known."""

from __future__ import annotations

import pandas as pd
import pytest

from analysis import db

CUSTOMERS = pd.DataFrame(
    {
        "customer_id": ["A", "B", "C", "D"],
        "signup_date": ["2024-01-05", "2024-01-20", "2024-02-10", "2025-03-01"],
        "acquisition_channel": ["referral", "paid_social", "referral", "organic"],
        "region": ["North", "South", "East", "West"],
    }
)

ORDERS = pd.DataFrame(
    [
        # id, customer, date, category, gross, discount, net, status
        ("O1", "A", "2024-01-05", "Furniture", 200.0, 0.0, 200.0, "completed"),
        ("O2", "B", "2024-01-20", "Decor", 50.0, 0.0, 50.0, "completed"),
        ("O3", "A", "2024-03-15", "Kitchen", 40.0, 0.0, 40.0, "completed"),
        ("O4", "C", "2024-02-10", "Decor", 30.0, 0.0, 30.0, "completed"),
        ("O5", "C", "2024-02-28", "Furniture", 300.0, 0.0, 300.0, "refunded"),
        ("O6", "A", "2025-01-10", "Kitchen", 100.0, 0.1, 90.0, "completed"),
        ("O7", "D", "2025-03-01", "Decor", 60.0, 0.0, 60.0, "completed"),
    ],
    columns=["order_id", "customer_id", "order_date", "category", "gross_revenue", "discount_pct", "net_revenue", "status"],
)

AB = pd.DataFrame(
    {
        "session_id": ["S1", "S2", "S3", "S4", "S5", "S6"],
        "session_date": ["2025-09-01"] * 6,
        "variant": ["control", "control", "control", "treatment", "treatment", "treatment"],
        "converted": [1, 0, 0, 1, 1, 0],
        "revenue": [40.0, 0.0, 0.0, 80.0, 30.0, 0.0],
        "shipping_fee": [4.95, 0.0, 0.0, 0.0, 4.95, 0.0],
    }
)


@pytest.fixture
def con(tmp_path):
    CUSTOMERS.to_csv(tmp_path / "customers.csv", index=False)
    ORDERS.to_csv(tmp_path / "orders.csv", index=False)
    AB.to_csv(tmp_path / "ab_test_sessions.csv", index=False)
    return db.connect(tmp_path)


def test_connect_explains_missing_data(tmp_path):
    with pytest.raises(FileNotFoundError, match="analysis.generate"):
        db.connect(tmp_path)


def test_monthly_kpis(con):
    m = db.query(con, "01_monthly_kpis")
    m.index = pd.to_datetime(m["month"])
    feb = m.loc["2024-02-01"]
    assert feb["revenue"] == 30.0  # the refunded order is excluded
    assert feb["orders"] == 1
    mar = m.loc["2024-03-01"]
    assert mar["new_customers"] == 0  # A's second order
    assert mar["returning_revenue"] == 40.0
    assert mar["returning_revenue_pct"] == 100.0
    # every completed order is counted exactly once
    assert m["revenue"].sum() == pytest.approx(ORDERS.query("status == 'completed'")["net_revenue"].sum())


def test_channel_performance_uses_first_year_customers_only(con):
    ch = db.query(con, "02_channel_performance").set_index("channel")
    assert "organic" not in ch.index  # D signed up in 2025
    assert ch.loc["referral", "customers"] == 2
    assert ch.loc["referral", "avg_orders"] == 2.0  # A: 3 orders, C: 1 completed
    assert ch.loc["referral", "repeat_rate_pct"] == 50.0
    assert ch.loc["referral", "revenue_per_customer"] == pytest.approx((330 + 30) / 2)
    assert ch.index[0] == "referral"  # sorted by value


def test_cohort_retention(con):
    c = db.query(con, "03_cohort_retention")
    c["cohort_month"] = pd.to_datetime(c["cohort_month"])
    first = c[c["months_since_first"] == 0]
    assert (first["retention_pct"] == 100.0).all()
    jan = c[c["cohort_month"] == "2024-01-01"].set_index("months_since_first")
    assert jan.loc[0, "cohort_size"] == 2  # A and B
    assert jan.loc[2, "active_customers"] == 1  # A came back in March
    assert jan.loc[2, "retention_pct"] == 50.0
    assert jan.loc[12, "active_customers"] == 1  # and again in January 2025


def test_rfm_segments(con):
    r = db.query(con, "04_rfm_segments").set_index("customer_id")
    assert sorted(r.index) == ["A", "B", "C", "D"]  # one row per customer with a completed order
    assert r.loc["A", "frequency"] == 3 and r.loc["A", "f_score"] == 3
    assert r.loc["C", "frequency"] == 1  # refund ignored
    assert r.loc["D", "recency_days"] == 1  # last order is the snapshot's latest day
    assert r[["r_score", "m_score"]].isin(range(1, 6)).all().all()
    assert r["segment"].notna().all()


def test_ab_test_summary(con):
    ab = db.query(con, "05_ab_test_summary").set_index("variant")
    assert ab.loc["control", "conversion_rate_pct"] == pytest.approx(33.33, abs=0.01)
    assert ab.loc["treatment", "avg_order_value"] == 55.0
    # control customers pay shipping, so net revenue equals revenue
    assert ab.loc["control", "net_revenue_per_session"] == ab.loc["control", "revenue_per_session"]
    # treatment absorbed shipping on the $80 order: (110 + 4.95 - 2 * 4.95) / 3
    assert ab.loc["treatment", "net_revenue_per_session"] == pytest.approx(35.017, abs=0.001)


def test_category_mix(con):
    cat = db.query(con, "06_category_mix").set_index("category")
    assert cat.loc["Kitchen", "revenue_last_year"] == 40.0
    assert cat.loc["Kitchen", "revenue_this_year"] == 90.0
    assert cat.loc["Kitchen", "growth_pct"] == 125.0
    assert cat.loc["Furniture", "refund_rate_pct"] == 50.0
    assert cat["share_pct"].sum() == pytest.approx(100.0, abs=0.2)
