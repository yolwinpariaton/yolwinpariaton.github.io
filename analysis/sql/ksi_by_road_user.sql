-- Killed or seriously injured (KSI) casualties by road user, with year-on-year change.
-- Police forces have been moving to injury-based recording, which classifies more injuries
-- as serious. DfT publishes an adjusted probability of 'serious' for each casualty so that
-- years stay comparable; adjusted_ksi uses it.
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
        casualty_severity,
        CASE
            WHEN casualty_severity = '1' THEN 1.0
            ELSE COALESCE(TRY_CAST(casualty_adjusted_severity_serious AS DOUBLE),
                          CASE WHEN casualty_severity = '2' THEN 1.0 ELSE 0.0 END)
        END AS ksi_weight
    FROM casualties_5y
),
yearly AS (
    SELECT year, road_user,
           COUNT(*) FILTER (WHERE casualty_severity IN ('1', '2')) AS ksi,
           ROUND(SUM(ksi_weight))                                  AS adjusted_ksi,
           COUNT(*) FILTER (WHERE casualty_severity = '1')         AS killed
    FROM grouped
    GROUP BY ALL
)
SELECT
    year, road_user, ksi, adjusted_ksi, killed,
    ROUND(100.0 * (adjusted_ksi - LAG(adjusted_ksi) OVER w) / LAG(adjusted_ksi) OVER w, 1) AS adjusted_change_pct
FROM yearly
WINDOW w AS (PARTITION BY road_user ORDER BY year)
ORDER BY road_user, year;
