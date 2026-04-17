# ⚡ Cyprus Energy Market Prices Forecaster

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19630966.svg)](https://doi.org/10.5281/zenodo.19630966)

> **Predict tomorrow's electricity prices in Cyprus — 48 half-hourly steps, one Tobit model.**

**Day-ahead electricity price forecasting tools for the Cyprus market.**

Published by the [SEMDR Project](https://semdrcy.replit.app) as open science
output OS-1.

**Licence:** [MIT](LICENSE)

---

## ✨ What you get

| Output | What it is |
|--------|------------|
| 📅 **Next-day forecast** | `next_day_price_forecast_YYYY-MM-DD_tobit.csv` — 48 rows, one full day |
| 📈 **In-sample backtest** | `tobit_predictions.csv` — predicted vs actual from your input file |
| 📊 **Per-day metrics** | Run the compare script → MAE, RMSE, MAPE per day |

---

## 🧮 Algorithm

**Tobit regression** — latent Gaussian outcome, censored at 0 (prices can’t go negative). Fitted by max likelihood (L-BFGS-B); prediction = expected value of the latent variable, then clipped at 0.

- **Preprocessing:** `StandardScaler` on features.
- **Features:** `price_lag_24h`, `eff_cloud`, `cdh` (cooling degree hours), `is_low_demand` (weekends + Cyprus holidays), `solar_weight`, `clearness`, `is_solar_peak`, `clearness_solar`, `slot` (0–47).
- **Calendar:** Cyprus holidays + moveable dates for low-demand flags.

---

## ⚙️ Parameters (`.env`)

Copy `.env.example` → `.env` and set:

| Variable | Description |
|----------|-------------|
| `INPUT_FILE` | Path to historical CSV: `timestamp`, `price`, `temperature`, `cloud_cover`. |
| `WEATHER_FORECAST_FILE` | *(optional)* Next-day weather CSV (48 rows). If set, used instead of repeating last day’s weather. |
| `MOVEABLE_DATES` | *(optional)* Moveable holidays (low-demand days), comma-separated `YYYY-MM-DD`. Default: Cyprus 2025–2026 dates. |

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

**“Actual”** = values **from the data in your file** (the `price` column in your input CSV), not a separate live feed.

**In-sample, per day:**
```bash
  python compare_forecast_tobit_per_day.py    # default: forecast_results/tobit_predictions.csv
```
Prints MAE, RMSE, MAPE (capped) per day and overall; writes `comparisons/tobit_forecast_vs_actual_per_day.csv`.

Or use `compare_tobit.py` for the same input → `comparisons/tobit_metrics_per_day.csv`.

**Next-day vs actuals:** merge your `next_day_price_forecast_YYYY-MM-DD_tobit.csv` with an actuals CSV on timestamp and compute MAE/RMSE/MAPE however you like.

---

## 📁 Input data

**Historical CSV** (`INPUT_FILE`): `timestamp`, `price`, `temperature`, `cloud_cover` (and optionally more; temp → `temp`, cloud_cover → `cloud_index` in code).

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
