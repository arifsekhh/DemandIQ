"""Benchmarks all 10 GeeksforGeeks regression techniques + Gradient Boosting on DemandIQ."""

import time
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.feature_selection import SequentialFeatureSelector
from sklearn.linear_model import (
    BayesianRidge,
    ElasticNet,
    Lasso,
    LinearRegression,
    Ridge,
)
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

from features import CATEGORICAL, TASKS, add_features

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent


def build_dense_pipeline(task, model, poly_degree=None):
    """Matches features.py exactly, with dense output so all sklearn regressors work."""
    if poly_degree:
        num_pipe = Pipeline([
            ("scale", StandardScaler()),
            ("poly", PolynomialFeatures(degree=poly_degree, include_bias=False)),
        ])
    else:
        num_pipe = StandardScaler()

    columns = ColumnTransformer([
        ("num", num_pipe, TASKS[task]["numeric"]),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
    ])
    return Pipeline([("prep", columns), ("model", model)])


def get_models(task):
    """All 10 GeeksforGeeks regression techniques + Arif's Gradient Boosting."""
    return {
        "Linear Regression": build_dense_pipeline(task, LinearRegression()),
        "Polynomial Regression (deg=2)": build_dense_pipeline(task, LinearRegression(), poly_degree=2),
        "Stepwise Regression (Forward)": build_dense_pipeline(
            task,
            Pipeline([
                ("sfs", SequentialFeatureSelector(
                    LinearRegression(), n_features_to_select="auto", direction="forward", cv=3
                )),
                ("lr", LinearRegression()),
            ]),
        ),
        "Decision Tree Regression": build_dense_pipeline(task, DecisionTreeRegressor(random_state=42)),
        "Random Forest Regression": build_dense_pipeline(
            task, RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        ),
        "Support Vector Regression (SVR)": build_dense_pipeline(task, SVR(kernel="rbf")),
        "Ridge Regression (L2)": build_dense_pipeline(task, Ridge(alpha=1.0)),
        "Lasso Regression (L1)": build_dense_pipeline(task, Lasso(alpha=0.01, max_iter=10000)),
        "ElasticNet Regression (L1+L2)": build_dense_pipeline(
            task, ElasticNet(alpha=0.01, l1_ratio=0.5, max_iter=10000)
        ),
        "Bayesian Linear Regression": build_dense_pipeline(task, BayesianRidge()),
        "Gradient Boosting (Deployed)": build_dense_pipeline(
            task, GradientBoostingRegressor(random_state=42)
        ),
    }


def main():
    df = add_features(pd.read_csv(ROOT / "data" / "sales_price_dataset.csv"))

    # Exact same listing split as src/train.py
    listing = df["product_name"] + "|" + df["store"]
    train_idx, test_idx = next(
        GroupShuffleSplit(test_size=0.2, random_state=42).split(df, groups=listing)
    )
    train, test = df.iloc[train_idx], df.iloc[test_idx]
    print(f"train: {len(train)} rows, test: {len(test)} rows\n")

    results = []
    for task, cfg in TASKS.items():
        features = cfg["numeric"] + CATEGORICAL
        y_train = np.log1p(train[cfg["target"]]) if cfg["log"] else train[cfg["target"]]
        actual = test[cfg["target"]]

        print(f"--- Evaluating Task: {task} ---")
        for name, pipe in get_models(task).items():
            t0 = time.time()
            pipe.fit(train[features], y_train)
            pred = pipe.predict(test[features])
            elapsed = time.time() - t0

            if cfg["log"]:
                # Prevent numeric overflow in expm1 if an unstable model extrapolates
                pred = np.clip(pred, -5.0, 12.0)
                pred = np.expm1(pred)

            mae = mean_absolute_error(actual, pred)
            rmse = mean_squared_error(actual, pred) ** 0.5
            r2 = r2_score(actual, pred)

            results.append({
                "task": task,
                "model": name,
                "MAE": round(mae, 3),
                "RMSE": round(rmse, 3),
                "R2": round(r2, 4),
                "time_sec": round(elapsed, 2),
            })
            print(f"  {name:<33} | MAE: {mae:7.3f} | RMSE: {rmse:7.3f} | R2: {r2:7.4f} | {elapsed:.2f}s")
        print()

    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)

    res_df = pd.DataFrame(results)
    csv_path = out_dir / "regression_benchmark.csv"
    res_df.to_csv(csv_path, index=False)
    print(f"Saved full table to: {csv_path}")

    # Plot Demand task R2 comparison for the report
    demand_df = res_df[res_df["task"] == "demand"].sort_values("R2", ascending=True)
    plt.figure(figsize=(10, 6))
    best_r2 = demand_df["R2"].max()
    colors = ["#10B981" if v == best_r2 else "#3B82F6" for v in demand_df["R2"]]
    plt.barh(demand_df["model"], demand_df["R2"], color=colors)
    plt.xlabel("R2 Score (Higher is Better)")
    plt.title("DemandIQ: Regression Techniques Comparison (Demand Forecasting)")
    left_lim = min(0.0, float(demand_df["R2"].min()) - 0.1)
    right_lim = max(0.8, float(best_r2) + 0.12)
    plt.xlim(left_lim, right_lim)
    for i, v in enumerate(demand_df["R2"]):
        plt.text(max(v, 0) + 0.01, i, f"{v:.4f}", va="center", fontsize=9)
    plt.tight_layout()
    img_path = out_dir / "regression_comparison.png"
    plt.savefig(img_path, dpi=300)
    print(f"Saved chart to: {img_path}")


if __name__ == "__main__":
    main()