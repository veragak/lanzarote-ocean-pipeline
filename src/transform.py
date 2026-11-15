"""Transform: turn the raw API data into clean daily tables."""

import json
import pandas as pd

# Load the raw marine data
with open("data/raw/marine_puerto_del_carmen.json") as f:
    marine = json.load(f)

# Turn the hourly part into a table
# Each ROW is one hour. There are 2 COLUMNS:
#   time                    -> the hour, e.g. "2022-11-23T06:00"
#   sea_surface_temperature -> the sea temperature at that hour (°C)
sea_temp_hourly = pd.DataFrame(marine["hourly"])

print("\n=== SEA TEMPERATURE (hourly) ===")
print("First rows:")
print(sea_temp_hourly.head())   # first 5 rows (hours)
print("Rows, columns:", sea_temp_hourly.shape)    # (number of rows, number of columns) -> (34872, 2)

# Turn the time text into real dates, so pandas can group by day
sea_temp_hourly["time"] = pd.to_datetime(sea_temp_hourly["time"])

# Group the 24 hours of each day into one row
# Each ROW is now one day. The day itself is the index (the row label on
# the left), not a column. There are 2 COLUMNS:
#   mean  -> the daily average sea temperature (°C)
#   count -> how many hours of that day had data (24 = complete day)
sea_temp_daily = sea_temp_hourly.groupby(sea_temp_hourly["time"].dt.date)["sea_surface_temperature"].agg(["mean", "count"])

print("\n=== SEA TEMPERATURE (daily) ===")
print("First rows:")
print(sea_temp_daily.head())   # first 5 rows (days)
print("Rows, columns:", sea_temp_daily.shape)    # (number of rows, number of columns) -> (1453, 2)

# Show only the rows (days) with fewer than 24 hours of data
print("\n=== DAYS WITH MISSING HOURS ===")
print("Days with fewer than 24 hours of data:")
print(sea_temp_daily[sea_temp_daily["count"] < 24])

# Turn the daily part (waves) into a table
# Each ROW is one day. There are 4 COLUMNS:
#   time                    -> the day, e.g. "2022-11-23"
#   wave_height_max         -> highest waves of the day (m)
#   wave_direction_dominant -> where the waves come from (°)
#   wave_period_max         -> longest time between waves (s)
waves_daily = pd.DataFrame(marine["daily"])

print("\n=== WAVES (daily) ===")
print("First rows:")
print(waves_daily.head())
print("Rows, columns:", waves_daily.shape)    # -> (1453, 4)

# Load the raw weather data
with open("data/raw/weather_puerto_del_carmen.json") as f:
    weather = json.load(f)

# Turn the daily part (wind, air, sun) into a table
# Each ROW is one day. There are 6 COLUMNS:
#   time                        -> the day, e.g. "2022-11-23"
#   wind_speed_10m_max          -> strongest wind of the day (km/h)
#   wind_gusts_10m_max          -> strongest gust of the day (km/h)
#   wind_direction_10m_dominant -> where the wind comes from (°)
#   temperature_2m_mean         -> average air temperature (°C)
#   shortwave_radiation_sum     -> solar energy of the day (MJ/m²)
weather_daily = pd.DataFrame(weather["daily"])

print("\n=== WEATHER (daily) ===")
print("First rows:")
print(weather_daily.head())
print("Rows, columns:", weather_daily.shape)    # -> (1453, 6)

# --- Join the three tables by day ---

# 1. Move the day from the index back into a normal column called "time"
sea_temp_daily = sea_temp_daily.reset_index()

# 2. Give the sea temperature columns clearer names
sea_temp_daily = sea_temp_daily.rename(columns={"mean": "sea_temp_mean", "count": "sea_temp_hours"})

# 3. Make "time" a real date in all three tables, so they match exactly
sea_temp_daily["time"] = pd.to_datetime(sea_temp_daily["time"])
waves_daily["time"] = pd.to_datetime(waves_daily["time"])
weather_daily["time"] = pd.to_datetime(weather_daily["time"])

# 4. Join: match the rows that have the same "time"
# Each ROW is one day. There are 11 COLUMNS: time + 2 (sea temperature)
# + 3 (waves) + 5 (weather)
daily = sea_temp_daily.merge(waves_daily, on="time").merge(weather_daily, on="time")

print("\n=== ALL DATA JOINED (daily) ===")
print("First rows:")
print(daily.head())
print("Rows, columns:", daily.shape)            # -> (1453, 11)
print("Columns:", list(daily.columns))         # all column names, even if the table is too wide

# --- Save the clean daily table ---
from pathlib import Path

# Create the data/clean folderha
Path("data/clean").mkdir(parents=True, exist_ok=True)

# Save the table as a CSV file (a plain table that Excel and BigQuery can read)
# index=False -> don't save the row numbers 0, 1, 2... (they are not data)
daily.to_csv("data/clean/daily_puerto_del_carmen.csv", index=False)

print("\nClean data saved! -> data/clean/daily_puerto_del_carmen.csv")
