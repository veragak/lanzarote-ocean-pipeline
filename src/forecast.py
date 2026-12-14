"""Forecast: predict next month's sea temperature (linear regression) and the next 12 months (SARIMA + drift)."""

import numpy as np
import pandas as pd
from google.cloud import bigquery
from sklearn.linear_model import LinearRegression
from statsmodels.tsa.statespace.sarimax import SARIMAX

SOURCE_TABLE = "lanzarote-ocean.ocean.sst_noaa_monthly"
FORECAST_TABLE = "lanzarote-ocean.ocean.sst_forecast"
FORECAST_12M_TABLE = "lanzarote-ocean.ocean.sst_forecast_12m"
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

# 6. The next 12 months: SARIMA + drift, the best model in notebooks/05_year_ahead_forecast.ipynb
#    (average error 0.4 °C one month ahead, 0.6 °C a year ahead). The model's 90% band is saved,
#    because in tests it contained the real value about 8 times out of 10.
series = noaa.set_index("month")["sst"].asfreq("MS")
sarima = SARIMAX(series, order=(1, 0, 0), seasonal_order=(0, 1, 1, 12), trend="c").fit(disp=False)
year_ahead = sarima.get_forecast(steps=12)
band = year_ahead.conf_int(alpha=0.1)

next_12 = pd.DataFrame({
    "month": [m.date() for m in year_ahead.predicted_mean.index],
    "predicted_sst": year_ahead.predicted_mean.round(2).values,
    "low": band.iloc[:, 0].round(2).values,
    "high": band.iloc[:, 1].round(2).values,
    "model": "SARIMA (1,0,0)(0,1,1,12) with drift",
    "trained_until": last_row["month"].date(),
})

print("\n=== NEXT 12 MONTHS ===")
print(next_12[["month", "predicted_sst", "low", "high"]].to_string(index=False))

client.delete_table(FORECAST_12M_TABLE, not_found_ok=True)
client.load_table_from_dataframe(next_12, FORECAST_12M_TABLE).result()
print("Saved to", FORECAST_12M_TABLE)
