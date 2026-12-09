-- Symmetric rate/mix split. Cells present in only one period receive an explicit support term.
WITH cells AS (
    SELECT source, comparison, model.spec, model.cell, count(*) AS n, avg(watch_120) AS rate
    FROM impression
    CROSS JOIN LATERAL (
        VALUES ('duration', duration_band),
               ('surface', surface),
               ('surface × duration', surface || ' / ' || duration_band)
    ) model(spec, cell)
    WHERE comparison IS NOT NULL
    GROUP BY source, comparison, model.spec, model.cell
), weights AS (
    SELECT *, n::DOUBLE / sum(n) OVER (PARTITION BY source, comparison, spec) AS w
    FROM cells
), paired AS (
    SELECT coalesce(e.source, l.source) AS source, coalesce(e.spec, l.spec) AS spec,
           coalesce(e.cell, l.cell) AS cell, coalesce(e.n, 0) AS n_early, coalesce(l.n, 0) AS n_late,
           coalesce(e.w, 0) AS w_early, coalesce(l.w, 0) AS w_late,
           e.rate AS rate_early, l.rate AS rate_late
    FROM (SELECT * FROM weights WHERE comparison = 'early') e
    FULL JOIN (SELECT * FROM weights WHERE comparison = 'late') l USING (source, spec, cell)
)
SELECT *,
       CASE WHEN n_early * n_late > 0 THEN (w_late - w_early) * (rate_early + rate_late) / 2 ELSE 0 END AS mix,
       CASE WHEN n_early * n_late > 0 THEN (rate_late - rate_early) * (w_early + w_late) / 2 ELSE 0 END AS within,
       CASE WHEN n_early * n_late = 0 THEN coalesce(w_late * rate_late, 0) - coalesce(w_early * rate_early, 0)
            ELSE 0 END AS support,
       coalesce(w_late * rate_late, 0) - coalesce(w_early * rate_early, 0) AS total
FROM paired ORDER BY source, spec, abs(total) DESC, cell;
