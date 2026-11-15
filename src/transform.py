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
sst = pd.DataFrame(marine["hourly"])

print(sst.head())   # first 5 rows (hours)
print(sst.shape)    # (number of rows, number of columns) -> (34872, 2)

# Turn the time text into real dates, so pandas can group by day
sst["time"] = pd.to_datetime(sst["time"])

# Group the 24 hours of each day into one row
# Each ROW is now one day. The day itself is the index (the row label on
# the left), not a column. There are 2 COLUMNS:
#   mean  -> the daily average sea temperature (°C)
#   count -> how many hours of that day had data (24 = complete day)
sst_daily = sst.groupby(sst["time"].dt.date)["sea_surface_temperature"].agg(["mean", "count"])

print(sst_daily.head())   # first 5 rows (days)
print(sst_daily.shape)    # (number of rows, number of columns) -> (1453, 2)

# Show only the rows (days) with fewer than 24 hours of data
print(sst_daily[sst_daily["count"] < 24])
