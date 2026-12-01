-- When are cyclists hurt? Cyclist casualties in Great Britain by day of week and hour.
-- day_of_week in STATS19: 1 = Sunday ... 7 = Saturday
SELECT
    CAST(col.day_of_week AS INTEGER)                         AS day_of_week,
    CAST(split_part(col."time", ':', 1) AS INTEGER)          AS hour,
    COUNT(*)                                                 AS casualties,
    SUM(CASE WHEN c.casualty_severity IN ('1', '2') THEN 1 ELSE 0 END) AS ksi
FROM casualties_5y AS c
JOIN collisions AS col USING (collision_index)
WHERE c.casualty_type = '1'
  AND col."time" LIKE '__:__'
GROUP BY ALL
ORDER BY day_of_week, hour;
