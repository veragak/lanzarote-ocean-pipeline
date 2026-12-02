"""Extract: download ocean data for Puerto del Carmen (Lanzarote)
from the Open-Meteo Marine API and save the raw response."""

import json
import requests
from datetime import date, timedelta
from pathlib import Path


END_DATE = date.today().isoformat()
print("End date:", END_DATE)

# The weather archive gets each new day a few hours late, so asking for "today"
# early in the morning returns an error. Ask for the weather up to yesterday.
WEATHER_END_DATE = (date.today() - timedelta(days=1)).isoformat()
print("Weather end date:", WEATHER_END_DATE)

# Create the folder for raw data if it doesn't exist (needed on a fresh computer)
Path("data/raw").mkdir(parents=True, exist_ok=True)

# Daily wave data + hourly sea surface temperature, from the first day
# SST is available (2022-11-23), in Canary Islands time
URL = f"https://marine-api.open-meteo.com/v1/marine?latitude=28.9231&longitude=-13.6658&daily=wave_height_max,wave_direction_dominant,wave_period_max&hourly=sea_surface_temperature&start_date=2022-11-23&end_date={END_DATE}&timezone=Atlantic/Canary"

# Call the API and read the answer as JSON
response = requests.get(URL, timeout=240) # wait at most 240 seconds (4 minutes), so the run never hangs if the API doesn't answer
# Stop here with a clear error if the API answered with an error (e.g. 400),
# instead of saving the error message as if it were data
response.raise_for_status()
data = response.json()

# Save the data exactly as it arrived (raw), so it can always be re-processed
with open("data/raw/marine_puerto_del_carmen.json", "w") as f:
    json.dump(data, f)

print("Data saved!")


# Getting wind temperature and others
WEATHER_URL = f"https://archive-api.open-meteo.com/v1/archive?latitude=28.9231&longitude=-13.6658&start_date=2022-11-23&end_date={WEATHER_END_DATE}&daily=wind_speed_10m_max,wind_gusts_10m_max,wind_direction_10m_dominant,temperature_2m_mean,shortwave_radiation_sum&timezone=Atlantic/Canary"

# Call the API and read the answer as JSON
weather_response = requests.get(WEATHER_URL, timeout=240) # same 4-minute limit
weather_response.raise_for_status()   # same check as above
weather_data = weather_response.json()

# Save the weather data exactly as it arrived (raw), so it can always be re-processed
with open("data/raw/weather_puerto_del_carmen.json", "w") as f:
    json.dump(weather_data, f)

print("Weather data saved!")