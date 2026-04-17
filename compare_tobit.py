#!/usr/bin/env python3
"""
Per-day MAE, RMSE, and capped MAPE from a CSV with timestamp + actual + predicted columns.

The forecaster does not write an in-sample fit file; build a merged CSV (e.g. join forecast to
realised prices on `timestamp`) and pass its path, or set `COMPARE_CSV`. Default column names are
`actual_price` and `predicted_price`; override with flags or env if yours differ.

Usage:
  python compare_tobit.py path/to/merged_actual_and_forecast.csv
  python compare_tobit.py data.csv --actual-col y_true --pred-col y_pred -o comparisons/out.csv

Optional environment (after `cp .env.example .env` or export):
  COMPARE_CSV           input CSV if you omit the positional path
  COMPARE_ACTUAL_COL    column name for actuals (default: actual_price)
  COMPARE_PRED_COL     column name for predictions (default: predicted_price)
  COMPARE_MAPE_FLOOR   minimum divisor for MAPE, stabilizes near-zero actuals (default: 10)
  COMPARE_OUT          output path for per-day metrics CSV (default: comparisons/metrics_per_day.csv)
"""
from __future__ import annotations

import argparse
import os
import sys

import pandas as pd
from dotenv import load_dotenv

load_dotenv()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Per-day MAE, RMSE, capped MAPE from a forecast CSV.")
    p.add_argument(
        "csv",
        nargs="?",
        default=None,
        help="Input CSV with timestamp, actual, and predicted columns (or set COMPARE_CSV).",
    )
    p.add_argument(
        "--actual-col",
        default=os.getenv("COMPARE_ACTUAL_COL", "actual_price").strip() or "actual_price",
        help="Column name for observed values.",
    )
    p.add_argument(
        "--pred-col",
        default=os.getenv("COMPARE_PRED_COL", "predicted_price").strip() or "predicted_price",
        help="Column name for predicted values.",
    )
    p.add_argument(
        "--mape-floor",
        type=float,
        default=float(os.getenv("COMPARE_MAPE_FLOOR", "10")),
        help="Clip actuals at this minimum before dividing for MAPE (avoids divide-by-near-zero).",
    )
    p.add_argument(
        "-o",
        "--out",
        default=os.getenv("COMPARE_OUT", "").strip() or "comparisons/metrics_per_day.csv",
        help="Write per-day aggregate metrics to this CSV path.",
    )
    return p.parse_args()


def main() -> int:
    args = parse_args()
    path = (args.csv or os.getenv("COMPARE_CSV", "").strip() or "").strip()
    if not path:
        print(
            "Missing input CSV: pass a path, or set COMPARE_CSV in the environment / .env.",
            file=sys.stderr,
        )
        return 2
    actual_col = args.actual_col
    pred_col = args.pred_col
    mape_floor = args.mape_floor

    if mape_floor <= 0:
        print("--mape-floor / COMPARE_MAPE_FLOOR must be positive.", file=sys.stderr)
        return 1

    if not os.path.isfile(path):
        print(f"File not found: {path}", file=sys.stderr)
        return 1

    df = pd.read_csv(path, parse_dates=["timestamp"])
    missing = [c for c in (actual_col, pred_col) if c not in df.columns]
    if missing:
        print(
            f"Missing column(s) {missing} in {path}. "
            f"Have: {list(df.columns)}. Use --actual-col / --pred-col.",
            file=sys.stderr,
        )
        return 1

    df["date"] = df["timestamp"].dt.date
    df["err"] = df[pred_col] - df[actual_col]
    df["abs_err"] = df["err"].abs()
    actual_for_mape = df[actual_col].clip(lower=mape_floor)
    df["pct_err"] = df["abs_err"] / actual_for_mape

    per_day = df.groupby("date").agg(
        rows=(actual_col, "count"),
        mean_actual=(actual_col, "mean"),
        mean_pred=(pred_col, "mean"),
        mae=("abs_err", "mean"),
        rmse=("err", lambda s: (s**2).mean() ** 0.5),
        mape_capped=("pct_err", lambda s: s.mean() * 100),
    ).round(2)
    per_day = per_day.rename(columns={"mape_capped": "MAPE_capped%"})
    per_day.index.name = "date"

    print("=" * 70)
    print("FORECAST VS ACTUAL — ERROR METRICS PER DAY")
    print("=" * 70)
    print(per_day.to_string())
    print("=" * 70)
    print(f"Overall MAE:  {df['abs_err'].mean():.2f}")
    print(f"Overall RMSE: {(df['err'] ** 2).mean() ** 0.5:.2f}")

    out_path = args.out
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    per_day.to_csv(out_path)
    print(f"Saved per-day metrics to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
