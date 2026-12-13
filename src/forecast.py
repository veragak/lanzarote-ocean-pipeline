"""Forecast: train the best model on all NOAA months and predict next month's sea temperature."""

import numpy as np
import pandas as pd
from google.cloud import bigquery
from sklearn.linear_model import LinearRegression

SOURCE_TABLE = "lanzarote-ocean.ocean.sst_noaa_monthly"
FORECAST_TABLE = "lanzarote-ocean.ocean.sst_forecast"
FEATURES = ["last_month", "last_year", "month_sin", "month_cos", "year"]

# 1. Read the monthly NOAA data from BigQuery
client = bigquery.Client(project="lanzarote-ocean")
noaa = client.query(f"SELECT month, sst FROM `{SOURCE_TABLE}` ORDER BY month").to_dataframe()
noaa["month"] = pd.to_datetime(noaa["month"])

# 2. The same features as the best model in notebooks/03_forecast.ipynb
noaa["last_month"] = noaa["sst"].shift(1)
noaa["last_year"] = noaa["sst"].shift(12)
noaa["month_sin"] = np.sin(2 * np.pi * noaa["month"].dt.month / 12)
noaa["month_cos"] = np.cos(2 * np.pi * noaa["month"].dt.month / 12)
noaa["year"] = noaa["month"].dt.year

# 3. Train on ALL the months we have (no test here: the model was already
#    tested in the notebook, with a hold-out test and six cross-validation periods)
train = noaa.dropna()
model = LinearRegression()
model.fit(train[FEATURES], train["sst"])

# 4. Build the features for the NEXT month, which doesn't exist in the data yet
last_row = noaa.iloc[-1]                                    # the last month with data
next_month = last_row["month"] + pd.DateOffset(months=1)    # the month to predict
sst_by_month = noaa.set_index("month")["sst"]               # look up a temperature by date

next_features = pd.DataFrame({
    "last_month": [last_row["sst"]],
    "last_year": [sst_by_month[next_month - pd.DateOffset(years=1)]],
    "month_sin": [np.sin(2 * np.pi * next_month.month / 12)],
    "month_cos": [np.cos(2 * np.pi * next_month.month / 12)],
    "year": [next_month.year],
})
prediction = model.predict(next_features[FEATURES])[0]

print("\n=== FORECAST ===")
print("Trained on data up to:", last_row["month"].date())
print("Prediction for", next_month.date(), ":", round(prediction, 2), "°C")

# 5. Save the forecast in BigQuery (delete first: new 60-day expiry in the Sandbox)
forecast = pd.DataFrame({
    "month": [next_month.date()],
    "predicted_sst": [round(prediction, 2)],
    "model": ["linear regression (month as a circle + year trend)"],
    "trained_until": [last_row["month"].date()],
})
client.delete_table(FORECAST_TABLE, not_found_ok=True)
client.load_table_from_dataframe(forecast, FORECAST_TABLE).result()
print("Saved to", FORECAST_TABLE)
