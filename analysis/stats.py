"""Small, tested statistics helpers used in the analysis.

I wrote these by hand instead of only calling a library, so I understand every step, and my tests check them
against hand calculations."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats


@dataclass(frozen=True)
class TestResult:
    control: float
    treatment: float
    difference: float  # treatment - control
    relative_lift: float  # difference / control
    ci_low: float
    ci_high: float
    p_value: float

    @property
    def significant(self) -> bool:
        return self.p_value < 0.05


def two_proportion_ztest(conv_a: int, n_a: int, conv_b: int, n_b: int, alpha: float = 0.05) -> TestResult:
    """Compare conversion rates of group A (control) and B (treatment).

    Uses the pooled standard error for the test and the unpooled one for the
    confidence interval, the standard textbook approach.
    """
    p_a, p_b = conv_a / n_a, conv_b / n_b
    # For the test I assume 'no difference', so both groups share one pooled rate.
    pooled = (conv_a + conv_b) / (n_a + n_b)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    z = (p_b - p_a) / se_pooled
    p_value = 2 * stats.norm.sf(abs(z))
    # For the interval I use each group's own rate, because I'm estimating how big the difference really is.
    se = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    margin = stats.norm.ppf(1 - alpha / 2) * se
    diff = p_b - p_a
    return TestResult(p_a, p_b, diff, diff / p_a, diff - margin, diff + margin, float(p_value))


def welch_ttest(a, b, alpha: float = 0.05) -> TestResult:
    """Compare the means of two samples without assuming equal variances."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    var_a, var_b = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = math.sqrt(var_a + var_b)
    # Welch's degrees of freedom: this is what lets the two groups have different spreads.
    dof = (var_a + var_b) ** 2 / (var_a**2 / (len(a) - 1) + var_b**2 / (len(b) - 1))
    diff = b.mean() - a.mean()
    p_value = stats.ttest_ind(b, a, equal_var=False).pvalue
    margin = stats.t.ppf(1 - alpha / 2, dof) * se
    return TestResult(a.mean(), b.mean(), diff, diff / a.mean(), diff - margin, diff + margin, float(p_value))


def sample_size_per_group(baseline: float, min_detectable_lift: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Visitors needed per group to detect a relative lift in a conversion rate."""
    # I used this before trusting the A/B result, to check whether the test had enough visitors to detect the lift.
    p1, p2 = baseline, baseline * (1 + min_detectable_lift)
    z_alpha, z_beta = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    p_bar = (p1 + p2) / 2
    n = (z_alpha * math.sqrt(2 * p_bar * (1 - p_bar)) + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(n / (p2 - p1) ** 2)


def top_share(values, top_fraction: float = 0.2) -> float:
    """Share of the total that comes from the top `top_fraction` of values (Pareto check)."""
    # Biggest first, then the share of the total that the top slice brings in.
    v = np.sort(np.asarray(values, dtype=float))[::-1]
    if v.sum() == 0:
        return 0.0
    k = max(1, math.ceil(len(v) * top_fraction))
    return float(v[:k].sum() / v.sum())
