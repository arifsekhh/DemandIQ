"""Splits the data, trains regression models for each task and reports test metrics."""


from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit

from features import TASKS, add_features, make_pipeline

ROOT = Path(__file__).resolve().parent.parent
MODELS = {
    "linear": lambda: LinearRegression(),
    "gradient_boosting": lambda: GradientBoostingRegressor(random_state=42),
}

df = add_features(pd.read_csv(ROOT / "data" / "sales_price_dataset.csv"))

# Same phone at the same store appears in several months, so split by listing
# to keep a listing's months from landing in both train and test.
listing = df["product_name"] + "|" + df["store"]
train_idx, test_idx = next(GroupShuffleSplit(test_size=0.2, random_state=42).split(df, groups=listing))
train, test = df.iloc[train_idx], df.iloc[test_idx]
print(f"train: {len(train)} rows, test: {len(test)} rows\n")

results = []
for task, cfg in TASKS.items():
    features = cfg["numeric"] + ["brand", "store", "month"]
    y_train = np.log1p(train[cfg["target"]]) if cfg["log"] else train[cfg["target"]]

    for name, build in MODELS.items():
        pipe = make_pipeline(task, build()).fit(train[features], y_train)
        pred = pipe.predict(test[features])
        pred = np.expm1(pred) if cfg["log"] else pred
        actual = test[cfg["target"]]

        results.append({
            "task": task, "model": name,
            "MAE": mean_absolute_error(actual, pred),
            "RMSE": mean_squared_error(actual, pred) ** 0.5,
            "R2": r2_score(actual, pred),
        })
        joblib.dump(pipe, ROOT / "models" / f"{task}_{name}.joblib")

print(pd.DataFrame(results).round(3).to_string(index=False))
