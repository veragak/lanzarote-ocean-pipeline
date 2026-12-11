"""Extract: monthly sea surface temperature for Lanzarote from NOAA OISST (1981 to today)."""

import xarray as xr
from google.cloud import bigquery

# NOAA OISST v2 high resolution, monthly means, read remotely (OPeNDAP):
# only the Lanzarote grid cell is downloaded, not the whole file
URL = "https://psl.noaa.gov/thredds/dodsC/Datasets/nosa.oisst.v2.highres/sst.mon.mean.nc"

# Grid cell next to Puerto del Carmen (longitude in 0-360: -13.625 + 360 = 346.375)
LAT = 28.875
LON = 346.375

ds = xr.open_dataset(URL)
noaa = ds["sst"].sel(lat=LAT, lon=LON).to_dataframe()

print("\n=== NOAA MONTHLY SEA TEMPERATURE ===")
print(noaa.head())
print("Rows, columns:", noaa.shape)


# Keep a simple table: one row per month, with the month and the sea temperature
monthly = noaa.reset_index()[["time", "sst"]]
monthly = monthly.rename(columns={"time": "month"})
monthly["month"] = monthly["month"].dt.date
monthly["sst"] = monthly["sst"].round(2)

print("\n=== CLEAN TABLE ===")
print(monthly.head())
print("Rows, columns:", monthly.shape)


# Where the table goes in BigQuery: project.dataset.table
TABLE_ID = "lanzarote-ocean.ocean.sst_noaa_monthly"


# Upload to BigQuery: delete the table first (new 60-day expiry in the Sandbox),
# then load the whole table again
client = bigquery.Client(project="lanzarote-ocean")
client.delete_table(TABLE_ID, not_found_ok=True)
job = client.load_table_from_dataframe(monthly, TABLE_ID)
job.result()

table = client.get_table(TABLE_ID)
print("\n=== TABLE IN BIGQUERY ===")
print("Table:", TABLE_ID)
print("Rows:", table.num_rows)

# NOAA long-term sea temperature (NetCDF, read remotely)
xarray==2026.12.0
netCDF4==1.7.4