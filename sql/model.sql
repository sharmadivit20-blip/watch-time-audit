-- Grain: one retained full source row. A shared timestamp is not an event identifier.
CREATE TABLE impression AS
WITH exact_rows AS (
    SELECT DISTINCT * FROM raw_impression
), typed AS (
    SELECT *, strptime(date::VARCHAR, '%Y%m%d')::DATE AS day
    FROM exact_rows
)
SELECT user_id, video_id, day, time_ms, tab, source,
       play_time_ms / 1000.0 AS watch_raw,
       least(play_time_ms, 120000) / 1000.0 AS watch_120,
       least(play_time_ms, 60000) / 1000.0 AS watch_60,
       CASE WHEN duration_ms > 0 THEN (play_time_ms >= duration_ms)::INTEGER END AS completed,
       (is_like + is_comment + is_forward + is_follow > 0)::INTEGER AS positive,
       play_time_ms = 0 AS zero_watch,
       duration_ms,
       CASE WHEN duration_ms <= 0 THEN 'Unknown'
            WHEN duration_ms <= 15000 THEN '≤15s'
            WHEN duration_ms <= 30000 THEN '15–30s'
            WHEN duration_ms <= 60000 THEN '30–60s'
            ELSE '>60s' END AS duration_band,
       CASE WHEN tab = 1 THEN 'Tab 1' ELSE 'Other tabs' END AS surface,
       CASE WHEN day BETWEEN DATE '2022-04-22' AND DATE '2022-04-28' THEN 'early'
            WHEN day BETWEEN DATE '2022-05-02' AND DATE '2022-05-08' THEN 'late' END AS comparison
FROM typed;

CREATE TABLE user_day AS
SELECT user_id, day, count(*) AS impressions, sum(watch_120) AS watch_seconds
FROM impression WHERE source = 'standard'
GROUP BY user_id, day;

CREATE TABLE activity_cohort AS
WITH first_seen AS (
    SELECT user_id, min(day) AS first_seen FROM user_day GROUP BY user_id
), ranked AS (
    SELECT u.user_id, u.day, f.first_seen, u.day - f.first_seen AS age,
           lag(u.day) OVER (PARTITION BY u.user_id ORDER BY u.day) AS prior_day
    FROM user_day u JOIN first_seen f USING (user_id)
)
SELECT * FROM ranked;
