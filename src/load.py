"""Load: upload the clean daily table to Google BigQuery."""

import pandas as pd
from google.cloud import bigquery

# Where the table goes in BigQuery: project.dataset.table
TABLE_ID = "lanzarote-ocean.ocean.daily"

# Read the clean table that transform.py saved
daily = pd.read_csv("data/clean/daily_puerto_del_carmen.csv")

# Turn "time" into a real date (day only, no hour),
# so BigQuery stores it as a DATE column
daily["time"] = pd.to_datetime(daily["time"]).dt.date

print("\n=== CLEAN TABLE TO LOAD ===")
print("Rows, columns:", daily.shape)

# Connect to BigQuery (it finds my login automatically)
client = bigquery.Client(project="lanzarote-ocean")

# WRITE_TRUNCATE -> replace the whole table every time I run this,
# so running it again never creates duplicate rows
job_config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")

# Delete the table first, so BigQuery creates it again with a new
# 60-day expiry (Sandbox). Otherwise it keeps its first expiry date.
client.delete_table(TABLE_ID, not_found_ok=True)


# Send the table to BigQuery and wait until it has finished
job = client.load_table_from_dataframe(daily, TABLE_ID, job_config=job_config)
job.result()

# Ask BigQuery what it now has, to check the load worked
table = client.get_table(TABLE_ID)

print("\n=== TABLE IN BIGQUERY ===")
print("Table:", TABLE_ID)
print("Rows:", table.num_rows)
print("Columns:", [field.name for field in table.schema])
print("Expires:", table.expires)   # Sandbox tables expire after 60 days
