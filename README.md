# Lanzarote from the Sea and from Space

An end-to-end data project about the island where I grew up. It combines ocean and weather data from public APIs with Sentinel-2 satellite images, and turns them into a cloud data pipeline, machine learning models and an interactive dashboard.

**Questions behind it**

- How does the sea temperature around Lanzarote change through the year, and can it be predicted?
- What are wave and wind conditions like, and how do they relate to each other?
- How do the La Geria vineyards change over time, seen from space (NDVI)?

## Status

🚧 Work in progress. Phase 1 (ocean data pipeline) is being built now.

| Step | What | Status |
|---|---|---|
| 1.1 Extract | Download 4 years of ocean and weather data from the Open-Meteo APIs and keep the raw JSON unchanged | ✅ Done |
| 1.2 Transform | Hourly sea temperature → daily values, data quality check, join with daily waves and weather into one clean table | ✅ Done |
| 1.3 Load | Load the clean table into Google BigQuery (`lanzarote-ocean.ocean.daily`) and query it with SQL | ✅ Done |
| 1.4 Automate | Daily refresh with GitHub Actions | 🔜 Next |
| 2 | Sentinel-2 satellite images (STAC), NDVI time series of La Geria vineyards | ⏳ Planned |
| 3 | Machine learning: sea temperature forecast and land-cover classification | ⏳ Planned |
| 4 | Interactive dashboard and map | ⏳ Planned |

## Data

| Source | Variables | Frequency |
|---|---|---|
| [Open-Meteo Marine API](https://open-meteo.com/en/docs/marine-weather-api) | Sea surface temperature; max wave height, dominant wave direction, max wave period | Hourly / daily |
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | Max wind speed and gusts, dominant wind direction, mean air temperature, solar radiation | Daily |

- Location: Puerto del Carmen, Lanzarote (28.9231, -13.6658)
- Period: 2022-11-23 to 2026-11-14 (1,453 days), Canary Islands time

## Pipeline so far

```
Open-Meteo APIs ──► extract.py ──► data/raw/*.json        (raw, never modified)
                                        │
                                        ▼
                                  transform.py ──► data/clean/daily_puerto_del_carmen.csv
                                                    1,453 days × 11 columns
                                        │
                                        ▼
                                  load.py ──► BigQuery: lanzarote-ocean.ocean.daily
                                                    queried with SQL
```

Example query (monthly average sea temperature, complete years):

```sql
SELECT
  EXTRACT(MONTH FROM time) AS month,
  ROUND(AVG(sea_temp_mean), 1) AS avg_sea_temp
FROM `lanzarote-ocean.ocean.daily`
WHERE time BETWEEN '2023-01-01' AND '2025-12-31'
GROUP BY month
ORDER BY month
```

The result matches the same calculation done in pandas, which validates the load.

## What I found so far

**Data quality.** Counting the hourly values per day showed a 12-day gap in the sea temperature (2025-01-30 to 2025-02-10) in the source data. I kept those days as missing instead of inventing values, and kept the number of hours per day (`sea_temp_hours`) as a quality flag. Whether to fill the gap will be decided in the modelling phase.

**Sea temperature through the year** (monthly average, complete years 2023–2025):

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20.0 | 19.1 | 19.1 | 19.8 | 20.7 | 22.0 | 22.8 | 23.5 | 23.1 | 23.0 | 22.1 | 20.9 |

The sea is coldest in February–March (~19 °C) and warmest in August (~23.5 °C): a range of only about 4.5 °C over the year.

**Wind and waves.** On 82% of days, the dominant wave direction is within 45° of the dominant wind direction, and on about 6 in 10 days both come from the north-east quadrant: the signature of the trade winds (alisios).

## Tech stack

- **Now:** Python, pandas, requests, Google BigQuery (SQL, Python client), Google Cloud CLI, Git/GitHub, VS Code, conda
- **Next:** GitHub Actions, dbt
- **Planned:** PySTAC, Xarray, Rasterio, GeoPandas, scikit-learn / XGBoost, QGIS, Streamlit

## How to run

```bash
conda create -n lanzarote python=3.12
conda activate lanzarote
pip install pandas requests google-cloud-bigquery pyarrow pandas-gbq

python src/extract.py     # download raw data into data/raw/
python src/transform.py   # build the clean daily table in data/clean/

# Load to BigQuery (needs a Google Cloud project and a login)
gcloud auth application-default login
python src/load.py        # upload the table to BigQuery
```

## Author

Vera Gak Anagrova · [veragak.github.io](https://veragak.github.io)
