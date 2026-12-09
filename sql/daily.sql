WITH daily AS (
    SELECT day, source, count(*) AS impressions, count(DISTINCT user_id) AS users,
           avg(watch_120) AS watch_120, avg(watch_60) AS watch_60, avg(watch_raw) AS watch_raw,
           avg(completed) AS completion, count(completed) AS known_duration,
           avg(positive) AS positive, avg(zero_watch::INTEGER) AS zero_watch
    FROM impression WHERE day >= DATE '2022-04-22'
    GROUP BY day, source
)
SELECT *, watch_120 - lag(watch_120) OVER (PARTITION BY source ORDER BY day) AS day_change
FROM daily ORDER BY source, day;
