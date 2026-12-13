"""What-if prediction: current price -> recommended price, units before and after."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from features import CATEGORICAL, TASKS, add_features

ROOT = Path(__file__).resolve().parent.parent
MODELS = {t: joblib.load(ROOT / "models" / f"{t}_gradient_boosting.joblib") for t in TASKS}


def predict(task, df):
    pred = MODELS[task].predict(df[TASKS[task]["numeric"] + CATEGORICAL])
    return np.expm1(pred) if TASKS[task]["log"] else pred


def what_if_many(products):
    """products: DataFrame with the model input columns. Returns one result row per product."""
    df = add_features(products).reset_index(drop=True)
    units_now = predict("demand", df)
    df["log_units_sold"] = np.log1p(units_now)
    df["price_change_pct"] = predict("price_change", df).clip(-10, 10)  # range seen in training
    units_after = predict("expected_units", df)

    return pd.DataFrame({
        "current_price": df["price"],
        "recommended_price": (df["price"] * (1 + df["price_change_pct"] / 100)).round(-2).astype(int),
        "change_pct": df["price_change_pct"].round(1),
        "current_units_per_month": units_now.round().astype(int),
        "expected_units_per_month": units_after.round().astype(int),
    })


def what_if(product):
    return what_if_many(pd.DataFrame([product])).to_dict("records")[0]


if __name__ == "__main__":
    example = {
        "brand": "Apple", "store": "Croma", "month": "2026-10",
        "price": 53000, "mrp": 69900, "competitor_avg_price": 51000, "unit_cost": 36000,
        "discount_pct": 24.2, "ram_gb": 6, "storage_gb": 128, "is_5g": 1,
    }
    for key, value in what_if(example).items():
        print(f"{key}: {value}")
