#!/usr/bin/env python3
"""
Compute MAE, RMSE, MAPE for Tobit predictions, per day.
Usage: python compare_tobit.py [csv_path]
Default: forecast_results/tobit_predictions.csv
"""
import sys
import os
import pandas as pd

CSV_PATH = "forecast_results/tobit_predictions.csv"

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else CSV_PATH
    df = pd.read_csv(path, parse_dates=["timestamp"])
    if "actual_price" not in df.columns or "predicted_price" not in df.columns:
        print(f"Expected columns 'actual_price' and 'predicted_price' in {path}")
        return

    df["date"] = df["timestamp"].dt.date
    df["err"] = df["predicted_price"] - df["actual_price"]
    df["abs_err"] = df["err"].abs()
    actual_cap10 = df["actual_price"].clip(lower=10)
    df["pct_err"] = df["abs_err"] / actual_cap10

    per_day = df.groupby("date").agg(
        rows=("actual_price", "count"),
        mean_actual=("actual_price", "mean"),
        mean_pred=("predicted_price", "mean"),
        mae=("abs_err", "mean"),
        rmse=("err", lambda s: (s ** 2).mean() ** 0.5),
        mape_capped=("pct_err", lambda s: s.mean() * 100),
    ).round(2)
    per_day = per_day.rename(columns={"mape_capped": "MAPE_capped%"})
    per_day.index.name = "date"

    print("=" * 70)
    print("TOBIT PREDICTIONS – ERROR METRICS PER DAY")
    print("=" * 70)
    print(per_day.to_string())
    print("=" * 70)
    print(f"Overall MAE:  {df['abs_err'].mean():.2f}")
    print(f"Overall RMSE: {(df['err'] ** 2).mean() ** 0.5:.2f}")

    out_path = os.path.join("comparisons", "tobit_metrics_per_day.csv")
    os.makedirs("comparisons", exist_ok=True)
    per_day.to_csv(out_path)
    print(f"Saved per-day metrics to {out_path}")

if __name__ == "__main__":
    main()
