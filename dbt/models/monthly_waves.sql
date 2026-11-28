-- Wave height per month, complete years 2023-2025
-- dbt saves the result as the table ocean.monthly_waves

SELECT
  EXTRACT(MONTH FROM time) AS month,
  ROUND(AVG(wave_height_max), 2) AS avg_daily_max_wave,
  ROUND(MAX(wave_height_max), 2) AS max_wave_height
FROM {{ source('ocean', 'daily') }}
WHERE time BETWEEN '2023-01-01' AND '2025-12-31'
GROUP BY month
ORDER BY month
