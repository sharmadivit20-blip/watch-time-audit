-- An observed early-window cohort provides a synthetic experiment variance template.
-- Its late-window exposure is incomplete and this does not estimate production variance.
WITH early AS (
    SELECT user_id, sum(watch_seconds) AS baseline
    FROM user_day WHERE day BETWEEN DATE '2022-04-22' AND DATE '2022-04-28'
    GROUP BY user_id
), late AS (
    SELECT user_id, sum(watch_seconds) AS outcome,
           max((day = DATE '2022-05-08')::INTEGER) AS d7
    FROM user_day WHERE day BETWEEN DATE '2022-05-02' AND DATE '2022-05-08'
    GROUP BY user_id
)
SELECT e.user_id, e.baseline, coalesce(l.outcome, 0) AS outcome, coalesce(l.d7, 0) AS d7
FROM early e LEFT JOIN late l USING (user_id)
ORDER BY e.user_id;
