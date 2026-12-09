WITH entrants AS (
    SELECT user_id, first_seen FROM activity_cohort
    WHERE age = 0 AND first_seen >= DATE '2022-04-22'
), bounds AS (SELECT max(day) AS last_day FROM user_day),
offsets AS (SELECT unnest([1, 7]) AS offset_days)
SELECT e.first_seen, o.offset_days, count(*) AS users,
       count(r.user_id) AS returned,
       count(r.user_id)::DOUBLE / count(*) AS rate
FROM entrants e CROSS JOIN offsets o CROSS JOIN bounds b
LEFT JOIN activity_cohort r ON r.user_id = e.user_id AND r.age = o.offset_days
WHERE e.first_seen + o.offset_days <= b.last_day
GROUP BY e.first_seen, o.offset_days
ORDER BY e.first_seen, o.offset_days;
