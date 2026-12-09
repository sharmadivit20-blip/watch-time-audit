# Design brief

**Question.** When mean watch time per recorded impression changes, how much comes from the types of videos and surfaces that were shown, and how much comes from changes within those groups? Would completion, next-day activity, and reactions support the same product decision?

| Candidate | Depth and product relevance | Data and identification | Decision |
|---|---|---|---|
| Mobile onboarding gate experiment | Clear retention decision and direct A/B inference | Public Cookie Cats table contains player-level outcomes. There are no session timestamps or exposure logs with which to investigate the mechanism. | Strong experimentation exercise, thinner behavioral SQL evidence. |
| Investor community onboarding | High relevance to activation and recurrent use | Public interaction datasets often lack installs, opportunity denominators and interventions. Access and consent complicate richer instrumentation. | Feasible descriptively, weaker fit to the video roles. |
| Video-feed watch-time diagnosis | Tests competing metrics and separates exposure mix from within-group outcomes. Naturally exercises event models, cohort SQL and design of a follow-up A/B test. | Public Kuaishou KuaiRand-Pure event logs, release checksum, vendor-documented random insertions, and clearly bounded coverage. No new policy experiment or production traffic denominators. | Selected. |
| Ranking objective replay | Relevant to Search & Recommendation and can exploit random item exposure | Replay assumptions and propensity support require care. Main deliverable would overlap with Attention Dynamics. | Keep random-exposure diagnostics, leave ranker training outside this project. |

## Analysis choices

Use the official April 22–May 8 intervention-period files from KuaiRand-Pure. Fix the first and final seven dates as the headline comparison, leaving the middle three outside that comparison. Use logged day labels instead of guessing a time zone for Unix timestamps. Keep standard and random impressions separate whenever estimating a contrast, and treat the combined log as the published mixture. Compare three predetermined cell definitions to see how the descriptive attribution depends on partition choice.

Primary product diagnostic: watch seconds per recorded impression, with zero-watch rows in the denominator. Cap at 120 seconds for the stable headline, and compute raw and 60-second-cap sensitivity. Completion and positive reactions are separate impression-weighted guardrails. D1 and D7 mean exact return to the released feed sample after a user's first observed date, with a mature cohort denominator. First observed does not imply acquisition. Define equal-weight user means separately from impression-weighted ratios.

The random inserts support examining watched outcomes of eligible randomly drawn content. The release lacks replacement opportunities for reconstructing inclusion probabilities, user-level assignment to policies, eligibility over time, and the full feed. Comparisons with standard impressions and duration-bucket associations stay descriptive. Design a prospective user-randomized experiment and validate the inference mechanics under synthetic null and alternative assignments generated from observed user-level dispersion.

## Source notes

- Gao et al. (2022), [KuaiRand](https://doi.org/10.1145/3511808.3557624). The publisher's experimental intervention substitutes randomly selected items into a small fraction of slots. The [schema and sampling notes](https://github.com/chongminggao/KuaiRand) flag that the meaning of the click indicator differs across display formats. This project uses direct watch time and positive-action flags.
- [KuaiRand Zenodo release](https://zenodo.org/records/10439422), DOI 10.5281/zenodo.10439422. The Pure version restricts standard interactions to items in the randomly exposed pool and is an analysis sample, not a platform census.
- Kitagawa (1955), [Components of a Difference Between Two Rates](https://doi.org/10.1080/01621459.1955.10501299). The symmetric two-factor decomposition spreads the rate–mix interaction evenly across the two terms.
- Fabijan et al. (2019), [Diagnosing Sample Ratio Mismatch in Online Controlled Experiments](https://doi.org/10.1145/3292500.3330722). SRM belongs at assignment and should trigger investigation before effects are interpreted.
- Dmitriev et al. (2017), [A Dirty Dozen: Twelve Common Metric Interpretation Pitfalls in Online Controlled Experiments](https://www.microsoft.com/en-us/research/publication/a-dirty-dozen-twelve-common-metric-interpretation-pitfalls-in-online-controlled-experiments/). Ratio denominators, population changes, and metric interpretation can change deployment decisions.
