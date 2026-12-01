-- Killed or seriously injured casualties by road user, with year-on-year change.
WITH grouped AS (
    SELECT
        CAST(collision_year AS INTEGER) AS year,
        CASE
            WHEN casualty_type = '0'                               THEN 'Pedestrian'
            WHEN casualty_type = '1'                               THEN 'Cyclist'
            WHEN casualty_type IN ('2','3','4','5','23','97')      THEN 'Motorcyclist'
            WHEN casualty_type IN ('8','9')                        THEN 'Car or taxi occupant'
            ELSE 'Other'
        END AS road_user,
        casualty_severity
    FROM casualties_5y
),
yearly AS (
    SELECT year, road_user,
           COUNT(*) FILTER (WHERE casualty_severity IN ('1', '2')) AS ksi,
           COUNT(*) FILTER (WHERE casualty_severity = '1')         AS killed
    FROM grouped
    GROUP BY ALL
)
SELECT
    year, road_user, ksi, killed,
    ROUND(100.0 * (ksi - LAG(ksi) OVER w) / LAG(ksi) OVER w, 1) AS ksi_change_pct
FROM yearly
WINDOW w AS (PARTITION BY road_user ORDER BY year)
ORDER BY road_user, year;
