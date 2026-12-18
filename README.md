# Demand IQ

**AI-Powered Demand Forecasting & Dynamic Pricing Engine for E-Commerce and Retail Operations**

Demand IQ forecasts how many units a product will sell each month and recommends the price that maximises profit. For every product it reports the current price, the recommended price, expected monthly units before and after the change, and the resulting monthly profit.

```
Apple iPhone 17 Pro 1 TB, Silver | Reliance Digital
price 174,900 -> 191,600 | units/month 18 -> 14 | profit/month 4.97L -> 6.20L
```

The current version is a working prototype applied to smartphones sold by six Indian retailers. The pipeline (data, features, models, recommendation, lookup tool) is category-independent and can be retrained on other product categories.

> **Important:** prices and product details are scraped from real stores. Sales volumes, unit cost and competitor price are **synthetic**, because no real sales data was available. The models learn the assumptions built into the simulation, not real market behaviour, so treat the output as a prototype of the pipeline, not as pricing advice. See [Limitations](#limitations).

## Capabilities

- **Demand forecasting:** predicts monthly unit sales for a product at a given price, store and month.
- **Dynamic pricing:** recommends a price change (within +/-10%) that maximises expected profit.
- **What-if analysis:** shows expected units and profit before and after the recommended change.
- **Catalogue lookup:** searches products by name and reports the above for every matching store listing, or exports the full catalogue to CSV.

## Data

### Collected from (6 stores)

| Store | Listings scraped |
|---|---|
| Samsung India | 162 |
| Reliance Digital | 125 |
| Croma | 125 |
| Vijay Sales | 120 |
| Poorvika | 120 |
| Sangeetha Mobiles | 120 |

772 listings were scraped on 6 October 2026 (`data/cleaned_products.csv`): product name, price, MRP, discount, store and URL. Accessories (cables, chargers, power banks, cases) were removed, leaving 710 smartphone listings from 16 brands, priced from about Rs 6,400 to Rs 2,29,900.

### Training dataset

`data/sales_price_dataset.csv` has 2,000 rows and 17 columns. Each row is one phone at one store in one month (Aug, Sep, Oct 2026).

| Source | Columns |
|---|---|
| Scraped | `product_name`, `store`, `mrp`, `price` (with small simulated month-to-month variation) |
| Parsed from the product name | `brand`, `ram_gb`, `storage_gb`, `is_5g`, `category` |
| Derived | `discount_pct`, `month` |
| Simulated | `competitor_avg_price`, `unit_cost`, `units_sold`, `recommended_price`, `price_change_pct`, `expected_units` |

`src/generate_sales_data.py` builds the dataset. The random seed is fixed, so it always produces the same file.

How the sales are simulated:

- Base demand depends on price tier, brand and store.
- Units fall as the price rises relative to the competitor price (price elasticity: stronger for budget phones, weaker for flagships).
- October carries a pre-festive demand boost.
- The recommended price is the one that maximises profit, `(price - unit cost) x units`, within +/-10% of the current price.

## Architecture

```
cleaned_products.csv          (scraped prices, 6 stores)
        |
        v
generate_sales_data.py        (parse specs, simulate demand, cost, recommendation)
        |
        v
sales_price_dataset.csv       (2,000 rows x 17 columns)
        |
        v
features.py + train.py        (feature engineering, 80/20 split, regression models)
        |
        v
models/*.joblib
        |
        v
predict.py  ->  search.py     (what-if prediction, product lookup, profit report)
```

### Models

Three regression tasks, each trained with two algorithms: Linear Regression (baseline) and Gradient Boosting. `predict.py` uses Gradient Boosting. An extended 11-model comparative benchmark is implemented in `src/benchmark_regressions.py`.

| Task | Predicts | Role |
|---|---|---|
| `demand` | units sold per month at the current price | demand forecast |
| `price_change` | recommended price change in % (clipped to +/-10%) | dynamic pricing |
| `expected_units` | units per month after the price change | impact of the change |

At prediction time the three are chained: demand, then price change, then expected units.

### Features

- Numeric: log price, price to competitor ratio, cost to competitor ratio, margin %, discount %, RAM, storage, 5G flag, log units sold (for the third task).
- Categorical (one-hot encoded): brand, store, month.
- The target for the two units models is log-transformed, because units are heavily skewed.

### Train/test split

80% train, 20% test, split by phone and store listing. The same listing appears in 2 to 3 months, so a random row split would leak a listing's months across train and test.

## Results (test set, 401 rows)

| Task | Model | MAE | R2 |
|---|---|---|---|
| Demand | Linear | 30.3 units | 0.53 |
| Demand | Gradient Boosting | 26.9 units | 0.62 |
| Price change | Linear | 1.37 % | 0.93 |
| Price change | Gradient Boosting | 0.44 % | 0.99 |
| Expected units | Linear | 5.5 units | 0.98 |
| Expected units | Gradient Boosting | 5.3 units | 0.99 |

Demand (R2 0.62) is the only realistic score. The other two are high because the models re-learn the formula used to generate the synthetic targets; expect them to drop on real data.

### Regression Techniques Benchmark (10 GeeksforGeeks Models + Gradient Boosting)

To justify model selection, all 10 standard regression techniques were evaluated alongside Gradient Boosting using the same leakage-free 80/20 listing-grouped split (`1,599` train rows, `401` test rows).

#### 1. Demand Forecasting (`units_sold` — Primary Realistic Benchmark)

| Regression Technique | MAE (Units) | RMSE (Units) | R² Score | Train Time |
| :--- | :---: | :---: | :---: | :---: |
| Linear Regression | 30.289 | 51.419 | 0.5262 | 0.03s |
| Polynomial Regression (deg=2) | 30.616 | 52.752 | 0.5013 | 0.03s |
| Stepwise Regression (Forward) | 30.175 | 49.852 | 0.5547 | 5.03s |
| Decision Tree Regression | 40.102 | 68.370 | 0.1624 | 0.04s |
| Random Forest Regression | 27.454 | 48.102 | 0.5854 | 0.38s |
| Support Vector Regression (SVR) | 29.947 | 52.220 | 0.5113 | 0.31s |
| Ridge Regression (L2) | 30.206 | 51.340 | 0.5277 | 0.02s |
| Lasso Regression (L1) | 29.383 | 49.962 | 0.5527 | 0.03s |
| ElasticNet Regression (L1+L2) | 29.646 | 50.204 | 0.5483 | 0.03s |
| Bayesian Linear Regression | 29.994 | 51.153 | 0.5311 | 0.03s |
| **Gradient Boosting (Deployed)** | **26.917** | **45.988** | **0.6210** | **0.44s** |

#### 2. Dynamic Pricing (`price_change_pct`) & Post-Pricing Impact (`expected_units`)

| Regression Technique | Price Change MAE (%) | Price Change R² | Expected Units MAE | Expected Units R² |
| :--- | :---: | :---: | :---: | :---: |
| Linear Regression | 1.370 | 0.9253 | 5.535 | 0.9837 |
| Polynomial Regression (deg=2) | 0.935 | 0.9688 | **3.983** | **0.9938** |
| Stepwise Regression (Forward) | 1.383 | 0.9250 | 5.439 | 0.9842 |
| Decision Tree Regression | 0.594 | 0.9767 | 8.397 | 0.9617 |
| Random Forest Regression | **0.394** | **0.9920** | 4.647 | 0.9908 |
| Support Vector Regression (SVR) | 0.748 | 0.9809 | 5.832 | 0.9855 |
| Ridge Regression (L2) | 1.358 | 0.9273 | 5.528 | 0.9838 |
| Lasso Regression (L1) | 1.346 | 0.9296 | 5.758 | 0.9802 |
| ElasticNet Regression (L1+L2) | 1.345 | 0.9300 | 5.653 | 0.9813 |
| Bayesian Linear Regression | 1.360 | 0.9269 | 5.534 | 0.9837 |
| **Gradient Boosting (Deployed)** | **0.440** | **0.9918** | **5.292** | **0.9888** |

**Key Findings:**
- On the realistic **Demand Forecasting** task, **Gradient Boosting** achieves the highest R² (`0.6210`) and lowest MAE (`26.917`), followed by **Random Forest** (`0.5854`).
- A single **Decision Tree** overfits heavily (`0.1624` on unseen phone listings), confirming why ensemble tree methods are required.
- **Stepwise (`0.5547`)** and **Lasso (`0.5527`)** slightly outperform plain Linear Regression (`0.5262`) by pruning noisy features, while linear/regularized models plateau around ~0.53–0.55 because they miss non-linear price elasticity and store/brand interactions.

## Project structure

```
demand_iq/
├── data/
│   ├── cleaned_products.csv        scraped prices from 6 stores
│   └── sales_price_dataset.csv     training dataset (synthetic sales)
├── src/
│   ├── generate_sales_data.py        # builds the sales and optimal-price dataset
│   ├── features.py                   # feature engineering and model pipeline
│   ├── train.py                      # trains and evaluates the regression models
│   ├── benchmark_regressions.py      # benchmarks all 10 GfG regression models + Gradient Boosting
│   ├── predict.py                    # what-if prediction from product parameters
│   └── search.py                     # look up a product and print a pricing + profit report
├── models/                           # trained joblib pipelines
├── outputs/                          # generated reports (predictions.csv, regression_benchmark.csv, regression_comparison.png)
└── requirements.txt
```

## Setup

Requires Python 3.10 or newer.

```
python -m venv venv
venv\Scripts\activate          # Windows PowerShell: .\venv\Scripts\Activate.ps1
source venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

## Usage

Run all commands from the project root.

```
python src/generate_sales_data.py   # rebuild the dataset (optional)
python src/train.py                 # train models and print test metrics
python src/benchmark_regressions.py # compare 11 regression models (saves CSV + chart in outputs/)
python src/predict.py               # single what-if example
python src/search.py iphone 17      # lookup by product name
python src/search.py                # all products, saved to outputs/predictions.csv
```

`search.py` output columns: current price, new price, change %, unit cost, units per month before and after, and monthly profit before and after (in lakh, `L`). Profit is `(price - unit cost) x units`.

To price a product that is not in the dataset, edit the `example` dictionary at the bottom of `src/predict.py` (price, MRP, competitor price, unit cost, brand, store and specs) and run `python src/predict.py`.

If scikit-learn shows a version warning when loading the models, run `python src/train.py` once to retrain on your installed version.

## Limitations

- **Synthetic sales.** `units_sold`, `unit_cost` and `competitor_avg_price` are simulated. Real price sensitivity may differ substantially.
- **Single category.** Only smartphones are covered. Other categories need their own data and retraining.
- **Chained models.** Because three separate models are chained, about 22% of recommendations predict a lower profit than the current price. Total predicted profit still rises overall, but individual rows can be wrong.
- **Narrow history.** The data covers three months of one year and a single scrape date, so seasonal patterns are not learned from real history.
- **No business guardrails yet.** There is no minimum margin or competitor price cap beyond the +/-10% price range.

## Roadmap

1. Replace the three chained models with one demand model that takes price as an input, then choose the price with the highest profit using a price search with guardrails.
2. Add cross-validation, a baseline comparison and feature importance.
3. Calibrate with real sales data and real unit costs, and re-scrape prices regularly to build a real price history.
4. Extend to more product categories.
5. Add a simple web interface for product lookup.
6. Add k-fold cross-validation and feature importance plots (11-model regression benchmark completed).

