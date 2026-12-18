# Lanzarote from the Sea and from Space

[![Daily ocean pipeline](https://github.com/veragak/lanzarote-ocean-pipeline/actions/workflows/daily-pipeline.yml/badge.svg)](https://github.com/veragak/lanzarote-ocean-pipeline/actions/workflows/daily-pipeline.yml)
[![Monthly sea temperature forecast](https://github.com/veragak/lanzarote-ocean-pipeline/actions/workflows/monthly-forecast.yml/badge.svg)](https://github.com/veragak/lanzarote-ocean-pipeline/actions/workflows/monthly-forecast.yml)

An end-to-end data project about the island where I grew up. It combines ocean and weather data from public APIs with Sentinel-2 satellite images, and turns them into a cloud data pipeline, machine learning models and an interactive dashboard.

**🌊 Live dashboard: [lanzarote-ocean.streamlit.app](https://lanzarote-ocean.streamlit.app)**, updated every day by the pipeline.

**Questions behind it**

- How does the sea temperature around Lanzarote change through the year, and can it be predicted?
- Is the sea around Lanzarote getting warmer over the decades?
- What are wave and wind conditions like, and how do they relate to each other?
- How do the La Geria vineyards change over time, seen from space (NDVI)?

## Status

🚧 Work in progress. Phases 1 to 3 are done: the ocean data pipeline runs every day on its own, 44 years of satellite sea temperature show that the sea around Lanzarote has warmed by about 1 °C since 1982, a forecast model predicts next month's sea temperature with half the error of a seasonal baseline, retrained automatically every month, and a [public dashboard](https://lanzarote-ocean.streamlit.app) shows it all, updated every day. Next: Sentinel-2 satellite images of the La Geria vineyards.

| Step | What | Status |
|---|---|---|
| 1.1 Extract | Download ocean and weather data from the Open-Meteo APIs, from 2022-11-23 up to today, and keep the raw JSON unchanged | ✅ Done |
| 1.2 Transform | Hourly sea temperature → daily values, data quality check, join with daily waves and weather into one clean table | ✅ Done |
| 1.3 Load | Load the clean table into Google BigQuery (`lanzarote-ocean.ocean.daily`) and query it with SQL | ✅ Done |
| 1.3b Model | dbt models on BigQuery: monthly summaries of sea temperature and waves, with data tests | ✅ Done |
| 1.4 Automate | Daily run on GitHub Actions, with keyless login to Google Cloud | ✅ Done |
| 1.5 Explore | Charts of seasons, differences between years and relationships in the data (EDA notebook) | ✅ Done |
| 1.6 Long-term | Monthly satellite sea temperature since 1981 (NOAA OISST) in the daily pipeline, a yearly dbt model and a warming analysis | ✅ Done |
| 2 | Machine learning: next month's sea temperature (baseline, linear regression, random forest, XGBoost, SARIMA, time-series cross-validation), retrained and saved to BigQuery every month | ✅ Done |
| 3 | Public dashboard (Streamlit), [live here](https://lanzarote-ocean.streamlit.app): today's sea and weather, every variable to explore, seasons, 44 years of sea temperature and all the forecasts. The daily pipeline publishes its data as CSV files, so the dashboard needs no keys or passwords | ✅ Done |
| 4 | Sentinel-2 satellite images (STAC), NDVI time series of La Geria vineyards, land-cover classification and map | 🔜 Next |

## Data

| Source | Variables | Frequency |
|---|---|---|
| [Open-Meteo Marine API](https://open-meteo.com/en/docs/marine-weather-api) | Sea surface temperature; max wave height, dominant wave direction, max wave period | Hourly / daily |
| [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) | Max wind speed and gusts, dominant wind direction, mean air temperature, solar radiation | Daily |
| [NOAA OISST v2 High Resolution](https://psl.noaa.gov/data/gridded/data.noaa.oisst.v2.highres.html) | Sea surface temperature from satellites, buoys and ships (monthly means, 0.25° grid) | Monthly |

- Location: Puerto del Carmen, Lanzarote (28.9231, -13.6658). For NOAA, the nearest 0.25° grid cell (28.875 N, 13.625 W), about 25 km wide.
- Period: Open-Meteo from 2022-11-23 (first day with sea temperature) up to today, in Canary Islands time, updated every day. NOAA from September 1981 up to the last published month.
- NOAA OI SST V2 High Resolution data provided by the NOAA PSL, Boulder, Colorado, USA, from their website at https://psl.noaa.gov

## Pipeline

Every day (scheduled for 07:00 UTC), GitHub Actions runs all the steps below on a fresh cloud machine:

```
Open-Meteo APIs ──► extract.py ──► data/raw/*.json        (raw, never modified)
                                        │
                                        ▼
                                  transform.py ──► data/clean/daily_puerto_del_carmen.csv
                                                    one row per day × 11 columns
                                        │
                                        ▼
                                  load.py ──► BigQuery: lanzarote-ocean.ocean.daily
                                        │
NOAA OISST ──► extract_noaa.py ─────────┼──► BigQuery: ocean.sst_noaa_monthly
(read remotely, one grid cell)          │
                                        ▼
                                  dbt run  ──► ocean.monthly_sea_temp
                                           ──► ocean.monthly_waves
                                           ──► ocean.yearly_sea_temp_noaa
                                  dbt test ──► 16 data tests

Every month (day 10), a second workflow:
ocean.sst_noaa_monthly ──► forecast.py ──► BigQuery: ocean.sst_forecast (next month's prediction)
```

## Automation

The workflow [`.github/workflows/daily-pipeline.yml`](.github/workflows/daily-pipeline.yml) runs the pipeline every day (and on demand with "Run workflow" in the Actions tab):

1. Install Python 3.12 and the pinned libraries from [`requirements.txt`](requirements.txt), so the cloud machine matches my local environment.
2. Log in to Google Cloud with **Workload Identity Federation**: GitHub gives the run a short-lived token, and Google lets only this repository act as a service account for one hour. No keys or passwords are stored anywhere.
3. Run extract → transform → load → `dbt run` → `dbt test`. If a step fails, the next ones don't run, so broken data never reaches the tables.
4. The NOAA step runs after the load and is allowed to fail (`continue-on-error`), so an outage of NOAA's server doesn't stop the daily data. Because a failed step then still shows green, I check that the table was actually rewritten.

A second workflow, [`.github/workflows/monthly-forecast.yml`](.github/workflows/monthly-forecast.yml), runs on day 10 of every month: NOAA's data is monthly and each month is published a few days after it ends, so the forecast follows the rhythm of the data. It retrains the model on all months and saves next month's prediction (see [Forecast](#forecast)).

Security: the service account only has two BigQuery roles (Data Editor and Job User), following least privilege.

The project uses the free BigQuery Sandbox, where tables expire after 60 days. The load step drops and recreates the daily table on each run, so its expiry is renewed every day.

## dbt models

The `dbt/` folder transforms the source tables inside BigQuery with SQL. Each model becomes a table:

| Model | What it contains |
|---|---|
| [`monthly_sea_temp`](dbt/models/monthly_sea_temp.sql) | Average sea temperature per month (2023–2025) and the number of days with data |
| [`monthly_waves`](dbt/models/monthly_waves.sql) | Average daily maximum wave height and highest wave per month (2023–2025) |
| [`yearly_sea_temp_noaa`](dbt/models/yearly_sea_temp_noaa.sql) | Average, coldest and warmest month of each complete year since 1982 (NOAA). `HAVING COUNT(sst) = 12` keeps only years with 12 months, so a new year enters automatically once it is complete |

Data tests ([`sources.yml`](dbt/models/sources.yml), [`schema.yml`](dbt/models/schema.yml)), 16 in total, all passing:

- the daily source table has exactly one row per day, and the NOAA table one row per month (unique and not null)
- each monthly summary has one row per month, with month values 1–12 and no missing averages
- the yearly NOAA summary has one row per year, no missing averages, and exactly 12 months in every year

```sql
-- dbt/models/monthly_sea_temp.sql
SELECT
  EXTRACT(MONTH FROM time) AS month,
  ROUND(AVG(sea_temp_mean), 1) AS avg_sea_temp,
  COUNT(sea_temp_mean) AS days_with_data
FROM {{ source('ocean', 'daily') }}
WHERE time BETWEEN '2023-01-01' AND '2025-12-31'
GROUP BY month
ORDER BY month
```

The monthly averages match the same calculation done in pandas, which validates the load.

## Forecast

Can next month's sea temperature be predicted? Notebook: [`notebooks/03_forecast.ipynb`](notebooks/03_forecast.ipynb). Monthly NOAA data (read from BigQuery), trained on 1982–2020 and tested on 2021–2026 (71 months), split by date so the model never sees the future.

| Model | MAE (°C) |
|---|---|
| Baseline: same month last year | 0.75 |
| Linear regression (last month, last year, month number) | 0.62 |
| Random forest | 0.47 |
| XGBoost | 0.48 |
| Linear regression, month as a circle (sine and cosine) | 0.39 |
| SARIMA (classic settings, and settings chosen by AIC on the training data) | 0.39 |
| **Linear regression, month as a circle + year trend** | **0.37** |

- **Features mattered most.** Describing the month as a circle cut the error from 0.62 to 0.39 °C with the same model: December and January become neighbours.
- **More complex was not better.** Random forest and XGBoost can't predict values above the ones they saw in training, and the test years were warmer than the training years (21.09 vs 20.37 °C on average), so they couldn't follow the warming.
- **The bias told the story.** Every model under-predicted on average (the sea keeps warming). Adding the year as a feature halved the bias (0.18 → 0.10 °C) and gave the best model.
- **Not luck.** In a time-series cross-validation over six periods (2001–2026, each trained only on earlier years), the best model beat the baseline every time, with a stable error of 0.35–0.43 °C.
- **In production.** [`src/forecast.py`](src/forecast.py) retrains the best model on all months and writes next month's prediction to `ocean.sst_forecast`, every month. First prediction: **21.57 °C for December 2026**.
- **Tomorrow, from today's conditions.** A short-term extra with the daily Open-Meteo data ([`notebooks/04_daily_forecast.ipynb`](notebooks/04_daily_forecast.ipynb)), tested on June–December 2026: tomorrow's sea temperature 0.108 °C MAE vs 0.123 for "tomorrow = today"; tomorrow's highest wave 0.149 m with a random forest vs 0.175 m (−15%), driven by today's waves and wind gusts. A cross-validation over six half-years (2024–2026) confirms both models beat "tomorrow = today" every time for the waves, with the forest's setting chosen on validation periods only. Weather services forecast tomorrow better with full ocean and atmosphere models; this shows how much today's observations alone can tell.

## What I found so far

**The sea around Lanzarote is warming.** With 44 complete years of NOAA satellite data (1982–2025), the yearly average sea temperature has a linear trend of **+0.23 °C per decade, about +1 °C since 1982**. Winters are less cold: the coldest month was 17.4–17.9 °C in 1982–1986 and 18.4–19.2 °C in 2021–2025. 2023 stands out as the warmest year in the series, with the highest yearly average (21.9 °C) and the warmest month (24.4 °C). Not every recent year is warm (2014–2015 had cold winters), so there is natural variation around the trend. These figures are for one 25 km grid cell and a straight-line trend: they show how much the sea has warmed, not why. Charts and code: [`notebooks/02_long_term_sst.ipynb`](notebooks/02_long_term_sst.ipynb).

The findings below, for the last four years in detail, are in the exploration notebook [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb), which reads the daily table straight from BigQuery.

**Data quality.** Counting the hourly values per day showed a 12-day gap in the sea temperature (2025-01-30 to 2025-02-10) in the source data. I kept those days as missing instead of inventing values, and kept the number of hours per day (`sea_temp_hours`) as a quality flag. Whether to fill the gap will be decided in the modelling phase.

**Sea temperature through the year** (monthly average, complete years 2023–2025):

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 20.0 | 19.1 | 19.1 | 19.8 | 20.7 | 22.0 | 22.8 | 23.5 | 23.1 | 23.0 | 22.1 | 20.9 |

The sea is coldest in February–March (~19 °C) and warmest in August (~23.5 °C): a range of only about 4.5 °C over the year.

**Differences between years.** Comparing the years month by month, June 2023 was 2.5 °C warmer than June 2024: the 2023 heat came early, which matches the record marine heatwave in the North Atlantic that year (a hypothesis that would need data from other areas to confirm). 2024 was the mildest year (warmest winter, coolest summer), and 2026 had both extremes: the coldest month (March, 18.2 °C) and the warmest (September, 24.3 °C). Four years are too few to talk about a long-term trend, which is why I added 44 years of NOAA data (see above).

**Air and sea.** Air and sea temperature have a strong positive correlation (0.83), because both follow the seasons. Both peak in August, but the sea changes less over the year (4.4 °C range vs 7.0 °C for the air) and cools down more slowly: in December the sea is still 3 °C warmer than the air.

**Waves through the year** (from `monthly_waves`): the biggest waves on average come in February–March (winter Atlantic storms, ~1.1 m daily maximum) and the calmest months are June and October (~0.8 m). The highest wave in 2023–2025 was 2.74 m, in April. Waves stay small because Puerto del Carmen is on the sheltered south-east coast.

**Wind and waves.** On 82% of days, the dominant wave direction is within 45° of the dominant wind direction (taking into account that the compass is a circle, so 350° and 10° are only 20° apart). This suggests that the waves at Puerto del Carmen are mostly created by the local trade winds (alisios), not by distant storms.

## Tech stack

- **Now:** Python, pandas, requests, Google BigQuery (SQL, Python client), dbt (models, tests), GitHub Actions, Google Cloud IAM (service account, Workload Identity Federation), Google Cloud CLI, Jupyter notebooks, matplotlib, seaborn, NumPy, xarray and NetCDF (read remotely with OPeNDAP), scikit-learn, XGBoost, statsmodels (SARIMA), Streamlit, Altair, Streamlit Community Cloud, Git/GitHub, VS Code, conda
- **Next:** PySTAC, Rasterio, GeoPandas, QGIS

## How to run

```bash
conda create -n lanzarote python=3.12
conda activate lanzarote
pip install -r requirements.txt

python src/extract.py     # download raw data into data/raw/
python src/transform.py   # build the clean daily table in data/clean/

# Load to BigQuery (needs a Google Cloud project and a login)
gcloud auth application-default login
python src/load.py        # upload the table to BigQuery
python src/extract_noaa.py  # monthly NOAA sea temperature since 1981 into BigQuery
python src/forecast.py      # train the forecast model and save next month's prediction

# Build and test the dbt models
cd dbt
dbt run                   # create the summary tables in BigQuery
dbt test                  # run the data tests
```

In the cloud, the same steps run automatically every day (see [Automation](#automation)).

## Author

Vera Gak Anagrova · [veragak.github.io](https://veragak.github.io)
