from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

from analysis import generate, stats


def test_two_proportion_ztest_matches_hand_calculation():
    # 10% vs 15% on 1,000 each: pooled p = 0.125, z = 0.05 / 0.014790 = 3.381
    r = stats.two_proportion_ztest(100, 1000, 150, 1000)
    assert r.difference == pytest.approx(0.05)
    assert r.relative_lift == pytest.approx(0.5)
    assert r.p_value == pytest.approx(2 * sps.norm.sf(0.05 / np.sqrt(0.125 * 0.875 * 0.002)))
    assert r.p_value == pytest.approx(0.000723, abs=1e-5)
    assert r.ci_low < 0.05 < r.ci_high and r.significant


def test_two_proportion_ztest_no_difference():
    r = stats.two_proportion_ztest(50, 1000, 50, 1000)
    assert r.difference == 0 and r.p_value == pytest.approx(1.0) and not r.significant


def test_welch_ttest_agrees_with_scipy():
    rng = np.random.default_rng(0)
    a, b = rng.normal(10, 2, 400), rng.normal(10.5, 3, 300)
    r = stats.welch_ttest(a, b)
    assert r.p_value == pytest.approx(sps.ttest_ind(b, a, equal_var=False).pvalue)
    assert r.difference == pytest.approx(b.mean() - a.mean())
    assert r.ci_low < r.difference < r.ci_high


def test_sample_size_matches_standard_calculators():
    # 10% baseline, detect 10% -> 12% at alpha 0.05 and 80% power: 3,841 per group
    assert stats.sample_size_per_group(0.10, 0.20) == 3841


def test_top_share():
    assert stats.top_share([100, 1, 1, 1, 1], 0.2) == pytest.approx(100 / 104)
    assert stats.top_share([5, 5, 5, 5], 0.5) == pytest.approx(0.5)
    assert stats.top_share([0, 0]) == 0.0


@pytest.fixture(scope="module")
def small_dataset(tmp_path_factory):
    return generate.generate(tmp_path_factory.mktemp("data"), seed=7, n_customers=300)


def test_generator_is_reproducible(small_dataset, tmp_path):
    again = generate.generate(tmp_path, seed=7, n_customers=300)
    for name, df in small_dataset.items():
        pd.testing.assert_frame_equal(df, again[name])


def test_generated_data_is_consistent(small_dataset):
    customers, orders, ab = small_dataset["customers"], small_dataset["orders"], small_dataset["ab_test_sessions"]
    assert customers["customer_id"].is_unique and orders["order_id"].is_unique
    assert set(orders["customer_id"]) <= set(customers["customer_id"])
    assert (orders["net_revenue"] <= orders["gross_revenue"]).all()
    assert orders["order_date"].between(generate.START, generate.END).all()
    assert set(orders["status"]) <= {"completed", "refunded"}
    # every customer's first order is on their sign-up date
    first = orders.groupby("customer_id")["order_date"].min()
    assert (first == customers.set_index("customer_id").loc[first.index, "signup_date"]).all()
    # treatment orders over the threshold never pay shipping
    free = ab[(ab["variant"] == "treatment") & (ab["revenue"] >= generate.FREE_SHIPPING_THRESHOLD)]
    assert (free["shipping_fee"] == 0).all()
    assert (ab.loc[ab["converted"] == 0, "revenue"] == 0).all()
