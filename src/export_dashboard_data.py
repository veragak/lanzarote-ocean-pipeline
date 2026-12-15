"""Export: save the tables the dashboard needs as small CSV files in dashboard/data/.

The published dashboard reads these files instead of BigQuery, so it needs no keys or passwords.
The data is public (sea temperature, waves, weather), so the files can be public too.
Runs every day at the end of the daily pipeline, which then commits the files to the repo.
"""

from pathlib import Path

from google.cloud import bigquery

OUTPUT_FOLDER = Path("dashboard/data")

# One CSV file per table: file name → SQL query
TABLES = {
    "daily": "SELECT * FROM `lanzarote-ocean.ocean.daily` ORDER BY time",
    "noaa_monthly": "SELECT month, sst FROM `lanzarote-ocean.ocean.sst_noaa_monthly` ORDER BY month",
    "yearly_sea_temp": "SELECT * FROM `lanzarote-ocean.ocean.yearly_sea_temp_noaa` ORDER BY year",
    "forecast_tomorrow": "SELECT * FROM `lanzarote-ocean.ocean.forecast_tomorrow`",
    "forecast_next_month": "SELECT * FROM `lanzarote-ocean.ocean.sst_forecast`",
    "forecast_12_months": "SELECT * FROM `lanzarote-ocean.ocean.sst_forecast_12m` ORDER BY month",
}

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
client = bigquery.Client(project="lanzarote-ocean")

print("\n=== EXPORT FOR THE DASHBOARD ===")
for name, query in TABLES.items():
    table = client.query(query).to_dataframe()
    table.to_csv(OUTPUT_FOLDER / f"{name}.csv", index=False)
    print(f"{name}.csv: {len(table)} rows")
