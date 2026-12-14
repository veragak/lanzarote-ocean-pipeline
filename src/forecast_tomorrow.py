"""Forecast tomorrow: train the next-day models on all daily data and save tomorrow's prediction.

The models and features are the ones tested in notebooks/04_daily_forecast.ipynb:
a linear regression for the sea temperature and a random forest for the highest wave.
Runs every day in the daily pipeline, after the load.
"""

import numpy as np
import pandas as pd
from google.cloud import bigquery
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

SOURCE_TABLE = "lanzarote-ocean.ocean.daily"
FORECAST_TABLE = "lanzarote-ocean.ocean.forecast_tomorrow"

SST_FEATURES = ["sea_temp_mean", "sst_yesterday", "temperature_2m_mean", "day_sin", "day_cos"]
WAVE_FEATURES = ["wave_height_max", "wave_yesterday", "wave_period_max",
                 "wind_speed_10m_max", "wind_gusts_10m_max", "day_sin", "day_cos"]

# 1. Read the daily data from BigQuery
client = bigquery.Client(project="lanzarote-ocean")
daily = client.query(f"SELECT * FROM `{SOURCE_TABLE}` ORDER BY time").to_dataframe()
daily["time"] = pd.to_datetime(daily["time"])

# 2. Targets (tomorrow, shift(-1)) and features (what we know today)
daily["sst_tomorrow"] = daily["sea_temp_mean"].shift(-1)
daily["wave_tomorrow"] = daily["wave_height_max"].shift(-1)
daily["sst_yesterday"] = daily["sea_temp_mean"].shift(1)
daily["wave_yesterday"] = daily["wave_height_max"].shift(1)
day_of_year = daily["time"].dt.dayofyear
daily["day_sin"] = np.sin(2 * np.pi * day_of_year / 365.25)
daily["day_cos"] = np.cos(2 * np.pi * day_of_year / 365.25)

# 3. Train on all days that have a known tomorrow (no test here: tested in the notebook)
sst_train = daily.dropna(subset=SST_FEATURES + ["sst_tomorrow"])
wave_train = daily.dropna(subset=WAVE_FEATURES + ["wave_tomorrow"])
sst_model = LinearRegression().fit(sst_train[SST_FEATURES], sst_train["sst_tomorrow"])
wave_model = RandomForestRegressor(n_estimators=300, min_samples_leaf=5, random_state=42)
wave_model.fit(wave_train[WAVE_FEATURES], wave_train["wave_tomorrow"])

# 4. Predict the day after the latest day, from the latest day's values
today = daily.iloc[[-1]]                       # double brackets: keep it as a one-row table
tomorrow = today["time"].iloc[0] + pd.Timedelta(days=1)
predicted_sst = sst_model.predict(today[SST_FEATURES])[0]
predicted_wave = wave_model.predict(today[WAVE_FEATURES])[0]

print("\n=== FORECAST FOR TOMORROW ===")
print("Latest day with data:", today["time"].iloc[0].date())
print("Sea temperature on", tomorrow.date(), ":", round(predicted_sst, 2), "°C")
print("Highest wave on", tomorrow.date(), ":", round(predicted_wave, 2), "m")

# 5. Save to BigQuery (delete first: new 60-day expiry in the Sandbox)
forecast = pd.DataFrame({
    "date": [tomorrow.date()],
    "predicted_sst": [round(predicted_sst, 2)],
    "predicted_wave": [round(predicted_wave, 2)],
    "trained_until": [today["time"].iloc[0].date()],
    "models": ["linear regression (sea temperature), random forest (highest wave)"],
})
client.delete_table(FORECAST_TABLE, not_found_ok=True)
client.load_table_from_dataframe(forecast, FORECAST_TABLE).result()
print("Saved to", FORECAST_TABLE)
