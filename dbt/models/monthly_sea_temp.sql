-- Average sea temperature per month, complete years 2023-2025
-- dbt saves the result as the table ocean.monthly_sea_temp

SELECT
  EXTRACT(MONTH FROM time) AS month,
  ROUND(AVG(sea_temp_mean), 1) AS avg_sea_temp,
  COUNT(sea_temp_mean) AS days_with_data
FROM {{ source('ocean', 'daily') }}
WHERE time BETWEEN '2023-01-01' AND '2025-12-31'
GROUP BY month
ORDER BY month
