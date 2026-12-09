-- Restrict to tab 1 and the duration buckets named in the brief.
SELECT source, user_id, duration_band, count(*) AS n,
       sum(watch_120) AS watch, sum(completed) AS completed, sum(positive) AS positive
FROM impression
WHERE day >= DATE '2022-04-22' AND tab = 1 AND duration_band IN ('≤15s', '30–60s')
GROUP BY source, user_id, duration_band ORDER BY source, user_id, duration_band;
