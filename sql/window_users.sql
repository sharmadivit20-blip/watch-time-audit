-- Sufficient statistics for paired user-cluster resampling. Preserve users seen in either window.
SELECT source, user_id,
       count(*) FILTER (comparison = 'early') AS n_early,
       count(*) FILTER (comparison = 'late') AS n_late,
       coalesce(sum(watch_120) FILTER (comparison = 'early'), 0) AS watch_early,
       coalesce(sum(watch_120) FILTER (comparison = 'late'), 0) AS watch_late,
       coalesce(sum(watch_60) FILTER (comparison = 'early'), 0) AS cap60_early,
       coalesce(sum(watch_60) FILTER (comparison = 'late'), 0) AS cap60_late,
       coalesce(sum(watch_raw) FILTER (comparison = 'early'), 0) AS raw_early,
       coalesce(sum(watch_raw) FILTER (comparison = 'late'), 0) AS raw_late,
       count(completed) FILTER (comparison = 'early') AS known_early,
       count(completed) FILTER (comparison = 'late') AS known_late,
       coalesce(sum(completed) FILTER (comparison = 'early'), 0) AS complete_early,
       coalesce(sum(completed) FILTER (comparison = 'late'), 0) AS complete_late,
       coalesce(sum(positive) FILTER (comparison = 'early'), 0) AS positive_early,
       coalesce(sum(positive) FILTER (comparison = 'late'), 0) AS positive_late
FROM impression WHERE comparison IS NOT NULL GROUP BY source, user_id ORDER BY source, user_id;
