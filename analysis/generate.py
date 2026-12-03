"""Generate the dataset for the Lumen Home case study.

I simulated this shop because real customer data is private. Lumen Home is a fictional online homewares store. The data is synthetic but
shaped like real e-commerce data: growth with holiday peaks, acquisition
channels that differ in customer quality, discounts, refunds, and an A/B test
on free shipping. A fixed seed makes every run produce identical files.

    python -m analysis.generate            # writes data/*.csv
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# Fixed seed: anyone who runs this gets exactly my data, so my numbers can be checked.
SEED = 42
START = date(2024, 1, 1)
END = date(2025, 12, 31)
N_CUSTOMERS = 9_000

# channel: (share of new customers, chance of a repeat purchase, basket size multiplier)
# I gave channels different repeat rates so the channel analysis has a real difference to find.
CHANNELS = {
    "organic": (0.30, 0.50, 1.00),
    "paid_search": (0.25, 0.40, 0.95),
    "paid_social": (0.20, 0.24, 0.85),
    "email": (0.10, 0.56, 1.05),
    "referral": (0.15, 0.60, 1.10),
}

# category: (share of orders, average basket in $, refund rate)
CATEGORIES = {
    "Furniture": (0.12, 240.0, 0.09),
    "Lighting": (0.18, 90.0, 0.04),
    "Textiles": (0.25, 55.0, 0.03),
    "Kitchen": (0.27, 42.0, 0.02),
    "Decor": (0.18, 35.0, 0.03),
}

REGIONS = {"North": 0.22, "South": 0.28, "East": 0.24, "West": 0.26}

# A/B test: flat $4.95 shipping (control) vs free shipping on orders over $50 (treatment)
AB_START = date(2025, 9, 1)
AB_DAYS = 28
AB_SESSIONS = 40_000
SHIPPING_FEE = 4.95
FREE_SHIPPING_THRESHOLD = 50.0

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "data"


def _lognormal(rng: np.random.Generator, mean, sigma: float, size=None):
    """Lognormal draw parameterised by its mean rather than by mu."""
    return rng.lognormal(np.log(mean) - sigma**2 / 2, sigma, size)


def _signup_weights(start: date, days: int) -> np.ndarray:
    """Relative chance of a customer signing up on each day."""
    weights = np.empty(days)
    for i in range(days):
        d = start + timedelta(days=i)
        w = 1 + 0.7 * i / days  # the business is growing
        if (d.month == 11 and d.day >= 20) or (d.month == 12 and d.day <= 20):
            w *= 2.0  # Black Friday to Christmas peak
        elif d.month in (6, 7, 8):
            w *= 0.85  # summer slowdown
        if d.weekday() >= 5:
            w *= 1.15  # weekends
        weights[i] = w
    return weights / weights.sum()


def generate_customers(rng: np.random.Generator, n: int = N_CUSTOMERS) -> pd.DataFrame:
    days = (END - START).days + 1
    offsets = np.sort(rng.choice(days, size=n, p=_signup_weights(START, days)))
    return pd.DataFrame(
        {
            "customer_id": [f"C{i:05d}" for i in range(1, n + 1)],
            "signup_date": [START + timedelta(days=int(o)) for o in offsets],
            "acquisition_channel": rng.choice(list(CHANNELS), size=n, p=[v[0] for v in CHANNELS.values()]),
            "region": rng.choice(list(REGIONS), size=n, p=list(REGIONS.values())),
        }
    )


def _order(rng: np.random.Generator, customer_id: str, day: date, basket_mult: float) -> dict:
    names = list(CATEGORIES)
    category = names[rng.choice(len(names), p=[v[0] for v in CATEGORIES.values()])]
    _, mean_basket, refund_rate = CATEGORIES[category]
    gross = round(float(_lognormal(rng, mean_basket * basket_mult, 0.5)), 2)
    promo_chance = 0.35 if day.month in (11, 12) else 0.15
    discount = float(rng.choice([0.10, 0.15, 0.20])) if rng.random() < promo_chance else 0.0
    return {
        "customer_id": customer_id,
        "order_date": day,
        "category": category,
        "gross_revenue": gross,
        "discount_pct": discount,
        "net_revenue": round(gross * (1 - discount), 2),
        "status": "refunded" if rng.random() < refund_rate else "completed",
    }


def generate_orders(rng: np.random.Generator, customers: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for c in customers.itertuples(index=False):
        _, repeat_p, basket_mult = CHANNELS[c.acquisition_channel]
        day, n = c.signup_date, 0
        while day <= END:
            rows.append(_order(rng, c.customer_id, day, basket_mult))
            n += 1
            # every purchase makes a customer a little more likely to come back
            if rng.random() > min(0.85, repeat_p + 0.08 * (n - 1)):
                break
            day = day + timedelta(days=int(rng.exponential(55)) + 7)
    orders = pd.DataFrame(rows).sort_values(["order_date", "customer_id"], kind="stable").reset_index(drop=True)
    orders.insert(0, "order_id", [f"O{i:06d}" for i in range(1, len(orders) + 1)])
    return orders


def generate_ab_test(rng: np.random.Generator, n: int = AB_SESSIONS) -> pd.DataFrame:
    variant = rng.choice(["control", "treatment"], size=n)  # 50/50 random assignment
    is_treatment = variant == "treatment"
    converted = rng.random(n) < np.where(is_treatment, 0.0372, 0.0320)
    basket = _lognormal(rng, np.where(is_treatment, 71.5, 68.0), 0.55, n).round(2)
    revenue = np.where(converted, basket, 0.0)
    pays_shipping = converted & (~is_treatment | (revenue < FREE_SHIPPING_THRESHOLD))
    return pd.DataFrame(
        {
            "session_id": [f"S{i:06d}" for i in range(1, n + 1)],
            "session_date": [AB_START + timedelta(days=int(d)) for d in rng.integers(0, AB_DAYS, size=n)],
            "variant": variant,
            "converted": converted.astype(int),
            "revenue": revenue,
            "shipping_fee": np.where(pays_shipping, SHIPPING_FEE, 0.0),
        }
    )


def generate(out_dir: Path = DEFAULT_OUT, seed: int = SEED, n_customers: int = N_CUSTOMERS) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    customers = generate_customers(rng, n_customers)
    tables = {
        "customers": customers,
        "orders": generate_orders(rng, customers),
        "ab_test_sessions": generate_ab_test(rng),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
    return tables


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    for name, df in generate(args.out, args.seed).items():
        print(f"{name:>17}: {len(df):>6,} rows")


if __name__ == "__main__":
    main()
