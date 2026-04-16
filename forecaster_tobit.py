import os
import pandas as pd
import numpy as np
import holidays
from dotenv import load_dotenv
from sklearn.preprocessing import StandardScaler
from scipy.optimize import minimize
from scipy.stats import norm

load_dotenv()
FORECAST_HORIZON = 48  # always next full day (48 half-hours)
WEATHER_FORECAST_FILE = os.getenv("WEATHER_FORECAST_FILE", "").strip()
# Moveable holidays (low-demand days); comma-separated YYYY-MM-DD from .env
_moveable_raw = os.getenv("MOVEABLE_DATES", "2025-03-03,2025-04-18,2025-04-21,2025-06-09,2026-03-03,2026-04-18,2026-04-21,2026-06-09").strip()
MOVEABLE_DATES = [d.strip() for d in _moveable_raw.split(",") if d.strip()]

# --- ROBUST TOBIT IMPLEMENTATION ---
class TobitModel:
    """A Scikit-Learn style Tobit Regressor (Left-Censored at 0)"""
    def __init__(self):
        self.coef_ = None
        self.intercept_ = None
        self.sigma_ = None

    def _ll_func(self, params, X, y, left_val):
        beta = params[:-1]
        sigma = params[-1]
        if sigma <= 0: return 1e10
        
        mu = np.dot(X, beta)
        censored = (y <= left_val)
        uncensored = ~censored
        
        # Likelihood for exact prices and censored (zero) prices
        ll_uncensored = norm.logpdf(y[uncensored], loc=mu[uncensored], scale=sigma)
        ll_censored = norm.logcdf((left_val - mu[censored]) / sigma)
        return -(np.sum(ll_uncensored) + np.sum(ll_censored))

    def fit(self, X, y, cens='left', left_val=0.0):
        # Add intercept column
        X_const = np.column_stack([np.ones(X.shape[0]), X])
        init_guess = np.append(np.zeros(X_const.shape[1]), y.std())
        
        res = minimize(self._ll_func, init_guess, args=(X_const, y, left_val), method='L-BFGS-B')
        
        self.intercept_ = res.x[0]
        self.coef_ = res.x[1:-1]
        self.sigma_ = res.x[-1]
        return self

    def predict(self, X):
        # Tobit prediction is the expected value of the latent variable
        return np.dot(X, self.coef_) + self.intercept_

# --- 1. DATA PREPARATION ---
INPUT_FILE = os.getenv("INPUT_FILE", "data/exported_market_prices_dataset_until_2026-03-03.csv")

df = pd.read_csv(INPUT_FILE, parse_dates=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)
# Map to names used in feature engineering
df["temp"] = df["temperature"]
df["cloud_index"] = df["cloud_cover"]

# --- 2. CYPRUS FEATURE ENGINEERING ---
df['slot'] = (df['timestamp'].dt.hour * 2) + (df['timestamp'].dt.minute // 30)
df['solar_weight'] = np.exp(-0.5 * ((df['slot'] - 25) / 6)**2)
df['eff_cloud'] = df['cloud_index'] * df['solar_weight']
df['cdh'] = (df['temp'] - 24.0).clip(lower=0)

# Solar-related: clearness (1 - cloud/100), solar peak flag, clearness × solar weight
df['clearness'] = 1 - df['cloud_index'] / 100
df['is_solar_peak'] = ((df['slot'] >= 18) & (df['slot'] <= 26)).astype(int)  # 09:00–13:00
df['clearness_solar'] = df['clearness'] * df['solar_weight']  # clear sky at solar peak → low price

cy_holidays = holidays.Cyprus()
df['is_low_demand'] = df['timestamp'].dt.date.apply(
    lambda x: 1 if (x in cy_holidays or x.strftime('%Y-%m-%d') in MOVEABLE_DATES or x.weekday() >= 5) else 0
)

df['price_lag_24h'] = df['price'].shift(48)
df_clean = df.dropna().copy()

# --- 3. MODEL SETUP ---
features = [
    'price_lag_24h', 'eff_cloud', 'cdh', 'is_low_demand', 'solar_weight',
    'clearness', 'is_solar_peak', 'clearness_solar', 'slot'
]
X = df_clean[features]
y = df_clean['price']

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# --- 4. TRAIN TOBIT MODEL ---
model = TobitModel()
model.fit(X_scaled, y, cens='left', left_val=0.0)

# --- 5. FORECAST NEXT DAY (with optional next-day weather) ---
next_day_start = df_clean["timestamp"].iloc[-1].normalize() + pd.Timedelta(days=1)
forecast_timestamps = pd.date_range(start=next_day_start, periods=FORECAST_HORIZON, freq="30min")
target_date = next_day_start.date() if hasattr(next_day_start, 'date') else pd.Timestamp(next_day_start).date()

# Load next-day weather forecast if available
weather_forecast_48 = None
if WEATHER_FORECAST_FILE and os.path.isfile(WEATHER_FORECAST_FILE):
    wf = pd.read_csv(WEATHER_FORECAST_FILE, parse_dates=["timestamp"])
    wf = wf.sort_values("timestamp").reset_index(drop=True)
    ts_date = pd.to_datetime(wf["timestamp"])
    if hasattr(ts_date.dtype, "tz") and ts_date.dtype.tz is not None:
        ts_date = ts_date.dt.tz_localize(None)
    wf_day = wf.loc[ts_date.dt.date == target_date].head(FORECAST_HORIZON)
    if len(wf_day) >= FORECAST_HORIZON:
        weather_forecast_48 = wf_day.iloc[:FORECAST_HORIZON].copy()
        weather_forecast_48["temp"] = weather_forecast_48["temperature"] if "temperature" in weather_forecast_48.columns else weather_forecast_48["temp"]
        weather_forecast_48["cloud_index"] = weather_forecast_48["cloud_cover"] if "cloud_cover" in weather_forecast_48.columns else weather_forecast_48["cloud_index"]

cy_holidays = holidays.Cyprus()

next_day_predictions = []
for step in range(FORECAST_HORIZON):
    slot = step
    ts = forecast_timestamps[step]
    # Price same time yesterday (previous day)
    price_lag_24h = df_clean["price"].iloc[-48 + step] if len(df_clean) >= 48 else df_clean["price"].iloc[-1]

    if weather_forecast_48 is not None:
        wrow = weather_forecast_48.iloc[step]
        temp = wrow["temp"]
        cloud_index = wrow["cloud_index"]
    else:
        # Reuse last day same half-hour
        row = df_clean.iloc[-48 + step]
        temp = row["temp"]
        cloud_index = row["cloud_index"]

    solar_weight = np.exp(-0.5 * ((slot - 25) / 6) ** 2)
    eff_cloud = cloud_index * solar_weight
    cdh = max(0.0, temp - 24.0)
    clearness = 1 - cloud_index / 100
    is_solar_peak = 1 if 18 <= slot <= 26 else 0
    clearness_solar = clearness * solar_weight
    is_low_demand = 1 if (ts.date() in cy_holidays or ts.strftime('%Y-%m-%d') in MOVEABLE_DATES or ts.weekday() >= 5) else 0

    feat_row = np.array([[price_lag_24h, eff_cloud, cdh, is_low_demand, solar_weight, clearness, is_solar_peak, clearness_solar, slot]])
    feat_scaled = scaler.transform(feat_row)
    pred = model.predict(feat_scaled)[0]
    next_day_predictions.append(max(0.0, pred))

# --- 6. WRITE NEXT-DAY FORECAST CSV ---
os.makedirs("forecast_results", exist_ok=True)
forecast_date = pd.Timestamp(next_day_start).strftime("%Y-%m-%d")
forecast_df = pd.DataFrame({"timestamp": forecast_timestamps, "forecast_price": next_day_predictions})
out_forecast_path = f"forecast_results/next_day_price_forecast_{forecast_date}_tobit.csv"
forecast_df.to_csv(out_forecast_path, index=False)
print(f"Next-day forecast saved to {out_forecast_path} ({len(next_day_predictions)} rows)")

# --- 7. IN-SAMPLE PREDICTIONS (optional, for backtest) ---
predictions_insample = model.predict(X_scaled)
df_clean.loc[:, 'predicted_price'] = np.maximum(predictions_insample, 0)
out_df = df_clean[['timestamp', 'price', 'predicted_price']].copy()
out_df.columns = ['timestamp', 'actual_price', 'predicted_price']
out_path = "forecast_results/tobit_predictions.csv"
out_df.to_csv(out_path, index=False)
print(f"In-sample predictions saved to {out_path}")