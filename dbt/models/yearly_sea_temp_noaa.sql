-- Sea temperature per year from NOAA OISST (1982 to the last complete year)
-- dbt saves the result as the table ocean.yearly_sea_temp_noaa
SELECT
  EXTRACT(YEAR FROM month) AS year,
  ROUND(AVG(sst), 2) AS avg_sst,
  ROUND(MIN(sst), 2) AS coldest_month_sst,
  ROUND(MAX(sst), 2) AS warmest_month_sst,
  COUNT(sst) AS months_with_data
FROM {{ source('ocean', 'sst_noaa_monthly') }}
GROUP BY year
HAVING COUNT(sst) = 12
ORDER BY year