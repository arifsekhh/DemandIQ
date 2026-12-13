"""Shared feature engineering and model definitions."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

CATEGORICAL = ["brand", "store", "month"]

# log=True means the model predicts log1p(target) because units are skewed
TASKS = {
    # units sold at the current price
    "demand": {
        "numeric": ["log_price", "price_to_comp", "discount_pct", "ram_gb", "storage_gb", "is_5g"],
        "target": "units_sold",
        "log": True,
    },
    # how much the price should move (%)
    "price_change": {
        "numeric": ["log_price", "price_to_comp", "cost_to_comp", "margin_pct", "discount_pct"],
        "target": "price_change_pct",
        "log": False,
    },
    # units after moving to the recommended price
    "expected_units": {
        "numeric": ["log_price", "log_units_sold", "price_change_pct", "price_to_comp", "discount_pct"],
        "target": "expected_units",
        "log": True,
    },
}


def add_features(df):
    df = df.copy()
    df["log_price"] = np.log(df["price"])
    df["price_to_comp"] = df["price"] / df["competitor_avg_price"]
    df["cost_to_comp"] = df["unit_cost"] / df["competitor_avg_price"]
    df["margin_pct"] = (df["price"] - df["unit_cost"]) / df["price"] * 100
    if "units_sold" in df:
        df["log_units_sold"] = np.log1p(df["units_sold"])
    return df


def make_pipeline(task, model):
    columns = ColumnTransformer([
        ("num", StandardScaler(), TASKS[task]["numeric"]),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    return Pipeline([("prep", columns), ("model", model)])
