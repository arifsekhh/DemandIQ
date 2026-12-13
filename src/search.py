"""Predicts for products in the dataset (latest month).

python src/search.py iphone 17     -> products whose name contains "iphone 17"
python src/search.py               -> every product, saved to outputs/predictions.csv
"""
import sys
from pathlib import Path

import pandas as pd

from predict import what_if_many

ROOT = Path(__file__).resolve().parent.parent

data = pd.read_csv(ROOT / "data" / "sales_price_dataset.csv")
latest = data[data["month"] == data["month"].max()]

term = " ".join(sys.argv[1:])
if term:
    latest = latest[latest["product_name"].str.contains(term, case=False, regex=False)]
    if latest.empty:
        sys.exit(f'No product found containing "{term}"')

result = pd.concat([latest[["product_name", "store"]].reset_index(drop=True), what_if_many(latest)], axis=1)
result["unit_cost"] = latest["unit_cost"].to_numpy()
# monthly profit = (price - unit cost) x units sold per month
result["profit_now"] = (result["current_price"] - result["unit_cost"]) * result["current_units_per_month"]
result["profit_after"] = (result["recommended_price"] - result["unit_cost"]) * result["expected_units_per_month"]
result = result[[
    "product_name", "store", "current_price", "recommended_price", "change_pct", "unit_cost",
    "current_units_per_month", "expected_units_per_month", "profit_now", "profit_after",
]]

if term:
    shown = result.rename(columns={
        "product_name": "Product", "store": "Store", "current_price": "Price",
        "recommended_price": "New price", "change_pct": "Chg %", "unit_cost": "Cost",
        "current_units_per_month": "Units", "expected_units_per_month": "Units new",
        "profit_now": "Profit", "profit_after": "Profit new",
    })
    shown["Product"] = shown["Product"].str.slice(0, 28)
    shown["Store"] = shown["Store"].str.split().str[0]
    money = "{:,}".format
    lakh = lambda x: f"{x / 1e5:.2f}L"
    print(shown.to_string(index=False, formatters={
        "Price": money, "New price": money, "Cost": money, "Profit": lakh, "Profit new": lakh,
    }))
    print("\nUnits and profit are per month. Profit = (price - cost) x units, shown in lakh (L).")
    print(f"Total profit for these {len(result)} listings: "
          f"{result['profit_now'].sum() / 1e5:.2f}L -> {result['profit_after'].sum() / 1e5:.2f}L")
else:
    (ROOT / "outputs").mkdir(exist_ok=True)
    result.to_csv(ROOT / "outputs" / "predictions.csv", index=False)
    print(f"Saved {len(result)} predictions to outputs/predictions.csv")
