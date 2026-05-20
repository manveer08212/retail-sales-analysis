"""
generate_data.py
Generates a synthetic retail transactional dataset with 100,000+ rows.
Run: python data/generate_data.py
"""

import pandas as pd
import numpy as np
import random
from pathlib import Path

np.random.seed(42)
random.seed(42)

N_ROWS     = 105_000
START_DATE = "2021-01-01"
END_DATE   = "2024-12-31"
OUTPUT_DIR = Path(__file__).parent

REGIONS = {
    "North": ["Chicago", "Detroit", "Minneapolis", "Milwaukee"],
    "South": ["Houston", "Atlanta", "Dallas", "Miami"],
    "East":  ["New York", "Philadelphia", "Boston", "Charlotte"],
    "West":  ["Los Angeles", "Seattle", "Denver", "Phoenix"],
}

CATEGORIES = {
    "Electronics":    {"sub": ["Laptops", "Phones", "Tablets", "Accessories"],    "price_range": (50, 1800)},
    "Clothing":       {"sub": ["Men's", "Women's", "Kids", "Sportswear"],          "price_range": (15, 250)},
    "Home & Garden":  {"sub": ["Furniture", "Decor", "Tools", "Plants"],           "price_range": (10, 900)},
    "Food & Beverage":{"sub": ["Beverages", "Snacks", "Dairy", "Produce"],         "price_range": (1, 80)},
    "Sports":         {"sub": ["Gym Equipment", "Outdoor", "Team Sports", "Yoga"], "price_range": (20, 600)},
    "Beauty":         {"sub": ["Skincare", "Makeup", "Haircare", "Fragrance"],     "price_range": (8, 300)},
}

PAYMENT_METHODS   = ["Credit Card", "Debit Card", "PayPal", "Cash", "Gift Card"]
CUSTOMER_SEGMENTS = ["Retail", "Wholesale", "Online", "VIP"]
CHANNELS          = ["In-Store", "Online", "Mobile App", "Phone"]


def generate_transactions(n: int) -> pd.DataFrame:
    date_range = pd.date_range(START_DATE, END_DATE, freq="D")
    dates = np.random.choice(date_range, size=n, replace=True)

    records = []
    for i, date in enumerate(dates):
        region   = random.choice(list(REGIONS.keys()))
        city     = random.choice(REGIONS[region])
        category = random.choice(list(CATEGORIES.keys()))
        sub_cat  = random.choice(CATEGORIES[category]["sub"])
        lo, hi   = CATEGORIES[category]["price_range"]

        unit_price = round(random.uniform(lo, hi), 2)
        quantity   = int(np.random.choice([1, 2, 3, 4, 5], p=[0.50, 0.25, 0.13, 0.07, 0.05]))
        discount   = random.choice([0.0, 0.0, 0.05, 0.10, 0.15, 0.20])
        cost_ratio = random.uniform(0.40, 0.75)
        cost       = round(unit_price * cost_ratio, 2)
        revenue    = round(unit_price * quantity * (1 - discount), 2)
        profit     = round((unit_price - cost) * quantity * (1 - discount), 2)

        records.append({
            "transaction_id":   f"TXN{100000 + i}",
            "date":             pd.Timestamp(date).strftime("%Y-%m-%d"),
            "customer_id":      f"CUST{random.randint(1000, 20000):05d}",
            "customer_segment": random.choice(CUSTOMER_SEGMENTS),
            "region":           region,
            "city":             city,
            "category":         category,
            "sub_category":     sub_cat,
            "product_id":       f"PROD{random.randint(100, 5000):04d}",
            "product_name":     f"{sub_cat} Item {random.randint(1, 200)}",
            "unit_price":       unit_price,
            "cost_per_unit":    cost,
            "quantity":         quantity,
            "discount":         discount,
            "revenue":          revenue,
            "profit":           profit,
            "payment_method":   random.choice(PAYMENT_METHODS),
            "channel":          random.choice(CHANNELS),
            "return_flag":      random.choices([0, 1], weights=[0.92, 0.08])[0],
        })

    df = pd.DataFrame(records).sort_values("date").reset_index(drop=True)
    return df


if __name__ == "__main__":
    print(f"Generating {N_ROWS:,} transactions …")
    df = generate_transactions(N_ROWS)
    out = OUTPUT_DIR / "transactions.csv"
    df.to_csv(out, index=False)
    print(f"✓ Saved {len(df):,} rows  →  {out}")
    print(df.dtypes)
