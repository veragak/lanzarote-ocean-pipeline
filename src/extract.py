"""Extract: download ocean data for Puerto del Carmen (Lanzarote)
from the Open-Meteo Marine API and save the raw response."""

import json
import requests

# Daily wave data + hourly sea surface temperature, from the first day
# SST is available (2022-11-23), in Canary Islands time
URL = "https://marine-api.open-meteo.com/v1/marine?latitude=28.9231&longitude=-13.6658&daily=wave_height_max,wave_direction_dominant,wave_period_max&hourly=sea_surface_temperature&start_date=2022-11-23&end_date=2026-11-14&timezone=Atlantic/Canary"

# Call the API and read the answer as JSON
response = requests.get(URL)
data = response.json()

# Save the data exactly as it arrived (raw), so it can always be re-processed
with open("data/raw/marine_puerto_del_carmen.json", "w") as f:
    json.dump(data, f)

print("Data saved!")

