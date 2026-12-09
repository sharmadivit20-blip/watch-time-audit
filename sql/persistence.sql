WITH daily AS (
    SELECT user_id, day, prior_day,
           CASE WHEN prior_day IS NULL THEN 'first observed'
                WHEN day - prior_day = 1 THEN 'consecutive day'
                ELSE 'reactivated in sample' END AS status
    FROM activity_cohort WHERE day >= DATE '2022-04-22'
)
SELECT day, status, count(*) AS active_users
FROM daily GROUP BY day, status ORDER BY day, status;
