# ⚡ Cyprus Energy Market Prices Forecaster

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19630966.svg)](https://doi.org/10.5281/zenodo.19630966)

> **Predict tomorrow's electricity prices in Cyprus — 48 half-hourly steps, one Tobit model.**

**Day-ahead electricity price forecasting tools for the Cyprus market.**

Published by the [SEMDR Project](https://semdrcy.replit.app) as open science
output OS-1.

**Licence:** [MIT](LICENSE)

---

## Note

This is a **reference implementation** published as part of the SEMDR project's open-science initiative (OS-1). It demonstrates the Tobit regression approach for day-ahead price forecasting in small island energy markets.

The model parameters, feature set, and configuration shipped here are illustrative defaults. Production forecasting systems typically require market-specific calibration, additional data sources, and ensemble methods.

---

## ✨ What you get

| Output | What it is |
|--------|------------|
| 📅 **Next-day forecast** | `next_day_price_forecast_YYYY-MM-DD_tobit.csv` — 48 rows, one full day |

---

## 🧮 Algorithm

**Tobit regression** — latent Gaussian outcome, censored at 0 (prices can’t go negative). Fitted by max likelihood (L-BFGS-B); prediction = expected value of the latent variable, then clipped at 0.

- **Preprocessing:** `StandardScaler` on features.
- **Features:** `price_lag_24h`, `cloud_cover` (raw %), `cdh` (cooling degree hours above `CDH_BASE_TEMP`), `is_low_demand` (weekends + Cyprus holidays + moveable dates), `slot` (0–47).
- **Calendar:** Cyprus holidays + moveable dates for low-demand flags.

---

## ⚙️ Parameters (`.env`)

Copy `.env.example` → `.env` and set:

| Variable | Description |
|----------|-------------|
| `INPUT_FILE` | Path to historical CSV: `timestamp`, `price`, `temperature`, `cloud_cover`. |
| `WEATHER_FORECAST_FILE` | *(optional)* Next-day weather CSV (48 rows). If set, used instead of repeating last day’s weather. |
| `MOVEABLE_DATES` | *(optional)* Moveable holidays (low-demand days), comma-separated `YYYY-MM-DD`. Default: Cyprus 2025–2026 dates. |
| `CDH_BASE_TEMP` | *(optional)* Base temperature (°C) for `cdh` = max(0, temp − base). Default: 25. |

Forecast length is fixed: **48 half-hours** (one full day).

---

## 🚀 Setup & run

**Quick start (macOS / Linux):**
```bash
  ./setup.sh
  python forecaster_tobit.py
```

**Quick start (Windows PowerShell):**
```powershell
.\setup.ps1
python forecaster_tobit.py
```

**Manual:**
```bash
    python -m venv venv
    source venv/bin/activate   # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env
    # Edit .env: INPUT_FILE and optionally WEATHER_FORECAST_FILE
    python forecaster_tobit.py
```

---

## 📉 Compare with actuals

The forecaster writes **`forecast_results/next_day_price_forecast_YYYY-MM-DD_tobit.csv`** (`timestamp`, `forecast_price`, 48 rows). No in-sample fit CSV is produced.

To evaluate: merge that file with realised prices on **`timestamp`** into one CSV with columns **`actual_price`** and **`predicted_price`** (rename from `price` / `forecast_price` if needed). The bundled `data/` history ends **2025-06-04**, so it cannot score a **2025-06-05** example forecast by itself—use any actuals file whose half-hours match the forecast.

```python
import pandas as pd
f = pd.read_csv("forecast_results/next_day_price_forecast_2025-06-05_tobit.csv", parse_dates=["timestamp"])
a = pd.read_csv("path/to/realised.csv", parse_dates=["timestamp"])
m = f.merge(a[["timestamp", "price"]], on="timestamp", how="inner").rename(
    columns={"price": "actual_price", "forecast_price": "predicted_price"}
)
m.to_csv("forecast_results/merged_eval.csv", index=False)
```

```bash
python compare_tobit.py forecast_results/merged_eval.csv   # or set COMPARE_CSV; -o / COMPARE_OUT for metrics path
```

`compare_tobit.py` prints per-day MAE / RMSE / capped MAPE (denominator floored via `--mape-floor` / `COMPARE_MAPE_FLOOR`, default 10) plus overall MAE and RMSE; use `--actual-col` / `--pred-col` if your names differ.

---

## 📁 Input data

**Historical CSV** (`INPUT_FILE`): `timestamp`, `price`, `temperature`, `cloud_cover` (and optionally more; `temperature` is copied to `temp` for `cdh`; `cloud_cover` is used raw in the model).

**Next-day weather** (`WEATHER_FORECAST_FILE`, optional): 48 half-hourly rows for the target day. This project uses **AccuWeather** for that. Columns: `timestamp`, `temperature`, `cloud_cover` (and optionally `humidity`, `wind_speed`, `is_daytime`).

---

## Related SEMDR open science outputs

| ID | Repository                                                                                                        | Description |
| --- |-------------------------------------------------------------------------------------------------------------------| --- |
| **OS-1** | **Current**                                                                                                       | Cyprus day-ahead electricity price forecasting tools |
| OS-2 | [cyprus-weather-electricity-prices](https://github.com/semdr-project/cyprus-weather-electricity-prices)           | Combined weather and electricity price dataset |
| OS-3 | [limassol-hotel-hvac-energyplus-dataset](https://github.com/semdr-project/limassol-hotel-hvac-energyplus-dataset) | Mediterranean hotel HVAC EnergyPlus simulation baselines |

See the [SEMDR Open Science landing page](https://github.com/semdr-project/semdr-open-science) for the full inventory.

---

## Acknowledgement

This work was carried out as part of the SEMDR project (Smart Energy Management & Demand Response Capabilities for Sustainable Industry, COM-CONCEPT-ENERGY/0624/0160), implemented within the framework of the Cyprus Recovery and Resilience Plan "Cyprus tomorrow" with funding from the European Union — NextGenerationEU, through the Research and Innovation Foundation.
