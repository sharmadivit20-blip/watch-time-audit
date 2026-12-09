# Analytical contracts

| Relation | Grain | Join or key contract |
|---|---|---|
| `raw_impression` | One release CSV row with source | Temporary staging in the build, dropped before handing off the mart. Check pinned checksum, all 19 headers, row counts, date ranges, flags and no invalid/null selected input. |
| `video_catalog` | One release catalog item | Unique non-null `video_id`. Only the ID is loaded. A left join counts uncovered events without accidentally filtering the population. |
| `impression` | One retained full-row distinct impression | No asserted event ID. The timestamp key is measured for collisions but does not drive deduplication. Unknown duration is retained for watch time and excluded from completion. |
| `user_day` | One row per observed user × day | Standard only. Aggregation prevents duplicate contribution to observed day activity. |
| `activity_cohort` | One user × observed standard day | First date from a grouped self-join. `LAG` supplies prior observed day. Cohorts match future activity on user and exact day offset. |
| `window_users.sql` | One row per source × user observed in either window | Numerators and denominators for both windows, including zeros for the unobserved window. User units feed a paired cluster bootstrap. |
| `decomposition.sql` | One row per source × specification × cell | A full outer join preserves one-window cells; window sums create weights. No raw user identifiers leave the pipeline. |
| `planning.sql` | One row per eligible early user | A left join preserves no-observed-use users, making the denominator an eligible cohort. Watch sums May 2–8. May 8 is D7 relative to May 1. |

## Metric algebra

Let each cell's period-specific proportion and mean be `w_E, w_L` and `r_E, r_L`. The mix term is `(w_L − w_E) × (r_L + r_E)/2`. The within term is `(r_L − r_E) × (w_L + w_E)/2`. Their sum is `w_L × r_L − w_E × r_E`. Cells with one missing period contribute to a separately labelled support term instead of receiving an invented counterfactual cell mean. On this release, all displayed comparison cells appear in both windows.

For return on day k, demand that first-observed date plus k is inside the export, and then left join on an exact observed day. Return is not “any event in the first k days.” Player-level activity before April 9 and beyond the sampled catalog is unobserved. One row per user-day avoids multiplying the denominator.

## Audit and implementation notes

- `results/dedup_check.csv` compares raw and cleaned rows, providing a direct sensitivity to inferred duplicate handling.
- `results/windows.csv` shows 60-second cap, raw watch and repeat-viewer estimates along with the primary 120-second cap.
- `results/study.json` embeds file fingerprints and analytical aggregates. Public outputs omit event rows, user-level sufficient statistics, and raw catalog files.
- DuckDB persists the normalized mart locally. Inputs and scratch data are gitignored. IDs are never interpreted as identities.
- The record's Zenodo page displays CC BY 4.0, while the author repository and archive license display CC BY-SA 4.0. Raw files are excluded and the project links to the original release. No relicensing of the dataset is asserted.
