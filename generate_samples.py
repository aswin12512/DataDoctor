"""Generates the six sample datasets (deterministic, seed 42). Run: python generate_samples.py"""
import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
OUT = Path(__file__).parent / "sample_data"
OUT.mkdir(exist_ok=True)


def pick(items, n, p=None):
    return rng.choice(items, n, p=p)


def sales(n=1500):
    prods = {"Laptop": ("Electronics", 900), "Phone": ("Electronics", 600), "Headphones": ("Electronics", 120),
             "Desk": ("Furniture", 300), "Chair": ("Furniture", 180), "Notebook": ("Stationery", 6), "Pen Set": ("Stationery", 15)}
    p = pick(list(prods), n)
    units = rng.integers(1, 15, n)
    price = np.array([prods[x][1] for x in p]) * rng.uniform(.9, 1.1, n)
    dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 730, n), unit="D")
    region = pick(["North", "South", "East", "West"], n, [.35, .3, .2, .15])
    rev = units * price
    df = pd.DataFrame({"order_date": dates.strftime("%Y-%m-%d"), "region": region, "product": p,
                       "category": [prods[x][0] for x in p], "units": units, "unit_price": price.round(2),
                       "revenue": rev.round(2), "cost": (rev * rng.uniform(.55, .8, n)).round(2),
                       "salesperson": pick(["Asha", "Ben", "Carla", "Dev", "Elena"], n)})
    df["profit"] = (df.revenue - df.cost).round(2)
    df.loc[rng.choice(n, 40, replace=False), "region"] = None          # missing
    df.loc[rng.choice(n, 30, replace=False), "revenue"] *= 12           # outliers
    df.loc[rng.choice(n, 20, replace=False), "product"] = " Laptop "     # whitespace
    return pd.concat([df, df.sample(25, random_state=1)], ignore_index=True)  # duplicates


def customers(n=800):
    signup = pd.to_datetime("2021-01-01") + pd.to_timedelta(rng.integers(0, 1400, n), unit="D")
    df = pd.DataFrame({"customer_id": [f"C{i:04d}" for i in range(n)], "age": rng.integers(18, 75, n),
                       "gender": pick(["Female", "Male", "Other"], n, [.48, .48, .04]),
                       "city": pick(["Austin", "Boston", "Chicago", "Denver", "Seattle"], n),
                       "segment": pick(["Consumer", "Corporate", "Small Business"], n, [.6, .25, .15]),
                       "signup_date": signup.strftime("%Y-%m-%d"), "orders": rng.poisson(6, n) + 1})
    df["total_spend"] = (df.orders * rng.gamma(4, 30, n)).round(2)
    df.loc[rng.choice(n, 30, replace=False), "age"] = np.nan
    return df


def attendance(n_emp=40, days=60):
    rows = []
    dates = pd.bdate_range("2025-01-06", periods=days)
    for e in range(n_emp):
        dep = ["Sales", "Engineering", "HR", "Finance", "Support"][e % 5]
        for d in dates:
            st = rng.choice(["Present", "Absent", "Late", "Leave"], p=[.82, .05, .09, .04])
            hrs = 0 if st in ("Absent", "Leave") else rng.normal(8, .8)
            rows.append((f"E{e:03d}", dep, d.strftime("%Y-%m-%d"), st, round(max(hrs, 0), 2)))
    return pd.DataFrame(rows, columns=["employee_id", "department", "date", "status", "hours_worked"])


def orders(n=2000):
    cat = {"Phone Case": 15, "Charger": 25, "Backpack": 60, "Sneakers": 85, "Watch": 150, "Blender": 70}
    prod = pick(list(cat), n)
    qty = rng.integers(1, 5, n)
    disc = pick([0, 5, 10, 20], n, [.5, .2, .2, .1])
    price = np.array([cat[x] for x in prod]) * rng.uniform(.95, 1.05, n)
    return pd.DataFrame({"order_id": [f"O{100000 + i}" for i in range(n)],
                         "order_date": (pd.to_datetime("2024-06-01") + pd.to_timedelta(rng.integers(0, 540, n), unit="D")).strftime("%Y-%m-%d"),
                         "customer_id": [f"C{x:04d}" for x in rng.integers(0, 600, n)], "product": prod, "quantity": qty,
                         "price": price.round(2), "discount_pct": disc, "total": (qty * price * (1 - disc / 100)).round(2),
                         "status": pick(["Delivered", "Shipped", "Returned", "Cancelled"], n, [.75, .1, .1, .05]),
                         "payment": pick(["Card", "PayPal", "COD"], n, [.6, .3, .1])})


def manufacturing(n=900):
    units = rng.normal(500, 60, n).round()
    return pd.DataFrame({"date": (pd.to_datetime("2025-01-01") + pd.to_timedelta(np.arange(n) // 3, unit="D")).strftime("%Y-%m-%d"),
                         "line": pick(["Line A", "Line B", "Line C"], n), "shift": ["Morning", "Evening", "Night"] * (n // 3),
                         "units_produced": units, "defects": (units * rng.uniform(.005, .05, n)).round(),
                         "downtime_min": rng.exponential(25, n).round(1)})


def churn(n=1500):
    tenure = rng.integers(1, 72, n)
    contract = pick(["Month-to-month", "One year", "Two year"], n, [.55, .25, .2])
    monthly = rng.normal(70, 25, n).clip(20, 150).round(2)
    calls = rng.poisson(1.5, n)
    logit = -0.8 + (contract == "Month-to-month") * 1.4 - tenure * .03 + calls * .25 + (monthly - 70) * .01
    churned = rng.random(n) < 1 / (1 + np.exp(-logit))
    return pd.DataFrame({"customer_id": [f"K{i:05d}" for i in range(n)], "tenure_months": tenure, "contract": contract,
                         "monthly_charges": monthly, "total_charges": (monthly * tenure).round(2), "support_calls": calls,
                         "churn": np.where(churned, "Yes", "No")})


if __name__ == "__main__":
    for name, fn in [("sales", sales), ("customers", customers), ("attendance", attendance),
                     ("ecommerce_orders", orders), ("manufacturing", manufacturing), ("churn", churn)]:
        d = fn(); d.to_csv(OUT / f"{name}.csv", index=False); print(name, d.shape)
