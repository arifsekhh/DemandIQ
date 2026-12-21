

"""
DemandIQ - Main Runner
AI-Powered Demand Forecasting & Dynamic Pricing Engine
"""

from pathlib import Path
import subprocess
import sys

import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent
SRC_DIR = PROJECT_DIR / "src"

DATA_FILE = PROJECT_DIR / "data" / "sales_price_dataset.csv"
OUTPUT_FILE = PROJECT_DIR / "outputs" / "regression_benchmark.csv"

TRAIN_FILE = SRC_DIR / "train.py"
BENCHMARK_FILE = SRC_DIR / "benchmark_regressions.py"
SEARCH_FILE = SRC_DIR / "search.py"


# --------------------------------------------------
# RUN PYTHON SCRIPTS
# --------------------------------------------------

def run_file(file_path, extra_args=None):

    if not file_path.exists():
        print(f"\nFile not found: {file_path}")
        return False

    command = [sys.executable, str(file_path)]

    if extra_args:
        command.extend(extra_args)

    print("\n" + "=" * 60)
    print(f"Running: {file_path.name}")
    print("=" * 60)

    result = subprocess.run(command, cwd=PROJECT_DIR)

    if result.returncode != 0:
        print(f"\nERROR: {file_path.name} failed.")
        return False

    print(f"\n{file_path.name} completed successfully.")
    return True


# --------------------------------------------------
# DISPLAY MODEL PERFORMANCE
# --------------------------------------------------

def show_model_performance():

    print("\n" + "=" * 85)
    print("                         DEMANDIQ MODEL PERFORMANCE")
    print("=" * 85)

    if not OUTPUT_FILE.exists():
        print("\nBenchmark results not found.")
        print("Run option 4 first to generate benchmark results.")
        return

    try:
        df = pd.read_csv(OUTPUT_FILE)

        required_columns = {
            "task", "model", "MAE", "RMSE", "R2", "time_sec"
        }

        if not required_columns.issubset(df.columns):
            print("\nInvalid benchmark CSV format.")
            print("Missing columns:", required_columns - set(df.columns))
            return

        if df.empty:
            print("\nNo model results available.")
            return

        for task in df["task"].dropna().unique():

            task_df = df[df["task"] == task].sort_values(
                by="R2", ascending=False
            )

            print("\n" + "-" * 85)
            print(f"TASK: {task.upper()}")
            print("-" * 85)

            print(
                f"{'MODEL':<39}"
                f"{'MAE':>10}"
                f"{'RMSE':>11}"
                f"{'R2':>11}"
                f"{'TIME':>10}"
            )

            print("-" * 85)

            for _, row in task_df.iterrows():

                print(
                    f"{str(row['model']):<39}"
                    f"{row['MAE']:>10.3f}"
                    f"{row['RMSE']:>11.3f}"
                    f"{row['R2']:>11.4f}"
                    f"{row['time_sec']:>9.2f}s"
                )

            best = task_df.iloc[0]

            print("\nBEST MODEL FOR", task.upper())
            print(f"Model : {best['model']}")
            print(f"MAE   : {best['MAE']}")
            print(f"RMSE  : {best['RMSE']}")
            print(f"R2    : {best['R2']}")

        print("\n" + "=" * 85)
        print("                         PERFORMANCE SUMMARY")
        print("=" * 85)

        print("Total models evaluated :", len(df))
        print("Total tasks evaluated  :", df["task"].nunique())

        print("\nMETRIC EXPLANATION")
        print("MAE  : Mean Absolute Error (lower is better)")
        print("RMSE : Root Mean Squared Error (lower is better)")
        print("R2   : R-squared score (higher is generally better)")
        print("TIME : Training and prediction time in seconds")

        print("\nBenchmark CSV:", OUTPUT_FILE)

    except (ValueError, OSError, KeyError, TypeError) as error:
        print("\nUnable to display model performance.")
        print("Error:", error)


# --------------------------------------------------
# MAIN MENU
# --------------------------------------------------

def main():

    print("\n")
    print("=" * 60)
    print("              DEMANDIQ MAIN RUNNER")
    print("       AI-POWERED RETAIL INTELLIGENCE SYSTEM")
    print("=" * 60)

    if not DATA_FILE.exists():
        print("\nDataset not found:", DATA_FILE)
        return

    (PROJECT_DIR / "models").mkdir(exist_ok=True)
    (PROJECT_DIR / "outputs").mkdir(exist_ok=True)

    while True:

        print("\n")
        print("-" * 60)
        print("                    MAIN MENU")
        print("-" * 60)

        print("1. Run complete pipeline")
        print("2. Train ML models")
        print("3. Search for a product")
        print("4. Run regression benchmark")
        print("5. View all model performance")
        print("0. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":

            print("\nStarting complete DemandIQ pipeline...")

            if run_file(TRAIN_FILE):
                if run_file(BENCHMARK_FILE):
                    run_file(SEARCH_FILE)

        elif choice == "2":

            run_file(TRAIN_FILE)

        elif choice == "3":

            product = input(
                "\nEnter product name (leave blank for all): "
            ).strip()

            run_file(
                SEARCH_FILE,
                [product] if product else None
            )

        elif choice == "4":

            run_file(BENCHMARK_FILE)

        elif choice == "5":

            show_model_performance()

        elif choice == "0":

            print("\nThank you for using DemandIQ!")
            break

        else:

            print("\nInvalid choice. Please select 0-5.")


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    main()


