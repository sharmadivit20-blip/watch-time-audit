---
title: "Watch Time Audit"
subtitle: "What changes when a short-video feed’s average moves?"
author: "Divit Sharma · Virginia Tech"
---

## Decision

The recorded standard-feed average did not show a clear decline between two seven-day windows. Mean capped watch time moved from **19.30 to 19.23 seconds per impression**, a change of **−0.08 seconds** (95% user-bootstrap interval **−0.35 to +0.21**). That headline masks a different result among users observed in both windows: giving each returning viewer equal weight, mean watch time fell **0.75 seconds** (interval **−1.15 to −0.36**). The samples and weights differ. A product team should verify telemetry coverage, then investigate recurring viewers and the combination of surface and video length before changing global ranking.

## Data and measures

KuaiRand records anonymized Kuaishou impressions and user actions. Its research intervention randomly replaced some ranked impressions with items from a candidate pool. The Pure export keeps only events for the 7,583 pool videos [1]. That restriction makes the source proportions and daily user counts unsuitable as platform traffic metrics. The project ingests all three log files (April 9–May 8, 2022), including prior standard logs for first-observed cohort construction. The two equally long diagnostic windows are April 22–28 and May 2–8. May 8 is the release boundary. Event day is the supplied calendar label.

The pipeline retained **2,600,671 events**, removing **21,997 exact duplicate rows**. It preserved **1,486 standard rows in excess of distinct timestamp keys** after exact deduplication. The key joins user, video, timestamp and tab, and is not treated as an impression ID. All video IDs resolve to the released catalog dimension. Missing duration is kept as its own bucket, and those impressions remain eligible for watch time. Completion excludes their rows because there is no reliable denominator. Positive action means at least one like, comment, forward or follow per impression. Watch time is capped at 120 seconds per impression for the main analysis and checked uncapped and at 60 seconds. Logging documentation distinguishes click from valid play across surfaces, so there is no pooled click rate [1].

## Diagnosis

The decomposition compares pooled standard impressions using the symmetric rate–mix split [2]. With **surface × duration** cells, the exposure mix contributed **+0.19 s** and within-cell viewing contributed **−0.27 s**. The largest negative within-cell term was tab 1 videos over 60 seconds (**−0.32 s** contribution), partly offset by their exposure share and other categories. Tab 1 accounts for roughly three quarters of standard impressions in the intervention-period release. Its public identifier is used without inferring a feed name. With surface alone, the mix contribution is **+0.30 s**. With duration alone it is **−0.04 s**. Aggregation changes attribution. These are exact descriptive decompositions, and the unobserved causes may include catalog turnover, audience changes, date shocks and measurement changes inside each cell.

Keeping duplicate rows gives a similar standard-feed delta of **−0.05 s**, although it lowers the level of the early estimate from 19.30 to 19.05 seconds. The uncapped difference is **+0.03 s** (interval **−0.35 to +0.42**). Completion and positive-action intervals also span zero. The early and late random-insert samples contain **288,335** and **723,362** events. Their **+0.40 s** change (interval **+0.29 to +0.51**) is a separate descriptive contrast under changing recorded exposure volume and audience. It cannot be used as a time-matched control for the standard feed.

Intervals resample users with replacement jointly across windows or buckets, using pre-aggregated SQL numerators and denominators and 2,000 seeded draws. The intervals account for repeat impressions by a viewer conditional on the observed dates and catalog. Shared shocks across viewers, reused videos and the search across alternative metrics can increase uncertainty. These intervals are pointwise; secondary findings are exploratory.

## A metric that would reverse the ranking

In tab 1 random inserts, videos up to 15 seconds completed **10.45%** of the time and averaged **4.42 watch seconds**. Videos over 30 through 60 seconds completed **3.81%** and averaged **6.38 watch seconds**. The long-minus-short differences are **+1.96 watch seconds** (interval **+1.87 to +2.04**) and **−6.64 percentage points of completion** (interval **−6.86 to −6.42**). Positive actions were also **0.19 percentage points lower** for the longer bundle. The standard logs show an even larger seconds difference, with selection by the existing ranker as one plausible explanation. The random insert protocol reduces personalization selection into shown items, but duration groups still contain different content and the released rows do not establish a randomized assignment of users to a new policy. These findings diagnose metric incentives. They do not estimate the effect of shortening a video or shipping a short-video rule.

## Return cohorts and the next experiment

Among **614 users** first observed in the intervention period with seven full calendar days of follow-up, **185 (30.1%)** had an exact day-seven standard impression. The cohort denominator looks back through the earlier exported standard logs. This is a return measure for the released catalog, and it cannot measure new-user activation or platform retention. Daily first-observed, consecutive and gap-return counts are available in the results.

If production coverage confirms the recurring-viewer decline, test a ranking adjustment that diversifies duration exposure for eligible regular feed users. Randomize by user; include everyone assigned in intention-to-treat metrics. Hold primary and guardrails fixed through seven complete days. The primary metric is capped watch seconds per assigned user, treating verified no-use as zero. Exact D7 return is a noninferiority guardrail with a proposed one-percentage-point loss margin. Also monitor impressions per user, positive actions per user and latency, using a pre-agreed launch rule. Diagnose sample ratio mismatch on assignments, then examine exposure joins and telemetry loss by arm before interpreting effect estimates [3,4].

For calibration, follow 22,377 users seen in the early window through May 2–8, with a May 1 planning landmark and May 8 as day seven. A **5% relative lift** is **4.16 additional seconds per assigned user** in this sample. At 80% marginal power, the normal approximation calls for **12,969 users per arm** for watch time and **27,811** for the 1 pp D7 guardrail. The larger figure meets the marginal targets under the planning inputs and is not joint power. Using 800 synthetic trials at 12,969 users per arm, the empirical-resampling Welch test rejects **4.5%** of A/A draws and **77.4%** at the imposed 5% lift. Effects are imposed by scaling one arm’s sampled totals, preserving zeros. Neither the projected lift nor the sample size is a production estimate. Recompute with real eligibility, activity, ramp and pre-experiment logs.

## References

1. Gao et al. (2022). KuaiRand: An Unbiased Sequential Recommendation Dataset with Randomly Exposed Videos. [Paper](https://doi.org/10.1145/3511808.3557624) · [Dataset](https://doi.org/10.5281/zenodo.10439422) · [Schema](https://github.com/chongminggao/KuaiRand)
2. Kitagawa (1955). Components of a Difference Between Two Rates. [Journal article](https://doi.org/10.1080/01621459.1955.10501299)
3. Dmitriev et al. (2017). A Dirty Dozen: Twelve Common Metric Interpretation Pitfalls in Online Controlled Experiments. [Microsoft Research](https://www.microsoft.com/en-us/research/publication/a-dirty-dozen-twelve-common-metric-interpretation-pitfalls-in-online-controlled-experiments/)
4. Fabijan et al. (2019). Diagnosing Sample Ratio Mismatch in Online Controlled Experiments. [Microsoft Research](https://www.microsoft.com/en-us/research/publication/diagnosing-sample-ratio-mismatch-in-online-controlled-experiments-a-taxonomy-and-rules-of-thumb-for-practitioners/)
