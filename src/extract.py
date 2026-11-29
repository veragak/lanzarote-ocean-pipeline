"""Extract: download ocean data for Puerto del Carmen (Lanzarote)
from the Open-Meteo Marine API and save the raw response."""

import json
import requests
from datetime import date
from pathlib import Path


END_DATE = date.today().isoformat()
print("End date:", END_DATE)

# Create the folder for raw data if it doesn't exist (needed on a fresh computer)
Path("data/raw").mkdir(parents=True, exist_ok=True)

# Daily wave data + hourly sea surface temperature, from the first day
# SST is available (2022-11-23), in Canary Islands time
URL = f"https://marine-api.open-meteo.com/v1/marine?latitude=28.9231&longitude=-13.6658&daily=wave_height_max,wave_direction_dominant,wave_period_max&hourly=sea_surface_temperature&start_date=2022-11-23&end_date={END_DATE}&timezone=Atlantic/Canary"

# Call the API and read the answer as JSON
response = requests.get(URL)
data = response.json()

# Save the data exactly as it arrived (raw), so it can always be re-processed
with open("data/raw/marine_puerto_del_carmen.json", "w") as f:
    json.dump(data, f)

print("Data saved!")


# Getting wind temperature and others
WEATHER_URL = f"https://archive-api.open-meteo.com/v1/archive?latitude=28.9231&longitude=-13.6658&start_date=2022-11-23&end_date={END_DATE}&daily=wind_speed_10m_max,wind_gusts_10m_max,wind_direction_10m_dominant,temperature_2m_mean,shortwave_radiation_sum&timezone=Atlantic/Canary"

# Call the API and read the answer as JSON
weather_response = requests.get(WEATHER_URL)
weather_data = weather_response.json()

# Save the weather data exactly as it arrived (raw), so it can always be re-processed
with open("data/raw/weather_puerto_del_carmen.json", "w") as f:
    json.dump(weather_data, f)

print("Weather data saved!")