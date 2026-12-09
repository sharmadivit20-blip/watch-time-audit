"""User-cluster uncertainty and prospective experiment planning."""
from collections import defaultdict
from math import ceil, sqrt

import numpy as np
from scipy.stats import norm, t


def ratios(sums, pairs):
    return np.stack([sums[..., a] / sums[..., b] for a, b in pairs], axis=-1)


def clustered(data, pairs, reps, seed):
    """Resample entire users, sharing the draw across both periods or both bundles."""
    rng = np.random.default_rng(seed)
    point = ratios(data.sum(axis=0), pairs)
    draws = []
    for start in range(0, reps, 32):
        indices = rng.integers(len(data), size=(min(32, reps - start), len(data)), dtype=np.int32)
        draws.append(ratios(data[indices].sum(axis=1), pairs))
    return point, np.concatenate(draws)


def summarize_contrast(point, draws):
    change = draws[:, 1] - draws[:, 0]
    low, high = np.quantile(change, (.025, .975))
    return dict(first=float(point[0]), second=float(point[1]), delta=float(point[1] - point[0]),
                lo=float(low), hi=float(high))


def window_statistics(records, reps):
    groups = defaultdict(list)
    for source, _, *values in records:
        groups[source].append(values)
    measures = {
        "watch_120": [(2, 0), (3, 1)], "watch_60": [(4, 0), (5, 1)],
        "watch_raw": [(6, 0), (7, 1)], "completion": [(10, 8), (11, 9)],
        "positive": [(12, 0), (13, 1)],
    }
    result = []
    for source, records in sorted(groups.items()):
        data = np.asarray(records, dtype=float)
        pairs = [pair for pair_group in measures.values() for pair in pair_group]
        point, draws = clustered(data, pairs, reps, 93011)
        for index, name in enumerate(measures):
            pos = slice(2 * index, 2 * index + 2)
            result.append(dict(source=source, metric=name, users=len(data),
                               **summarize_contrast(point[pos], draws[:, pos])))
        paired = data[(data[:, 0] > 0) & (data[:, 1] > 0)]
        user_means = np.column_stack((paired[:, 2] / paired[:, 0], paired[:, 3] / paired[:, 1],
                                      np.ones(len(paired))))
        point, draws = clustered(user_means, [(0, 2), (1, 2)], reps, 93012)
        result.append(dict(source=source, metric="watch_120_repeat_user_mean", users=len(paired),
                           **summarize_contrast(point, draws)))
    return result


def bundle_statistics(records, reps):
    by_source = defaultdict(dict)
    for source, user, duration, *values in records:
        by_source[source].setdefault(user, {})[duration] = values
    rows = []
    for source, users in sorted(by_source.items()):
        data = np.asarray([values.get("≤15s", [0]*4) + values.get("30–60s", [0]*4)
                           for values in users.values()], dtype=float)
        names = ("watch_120", "completion", "positive")
        point, draws = clustered(data, [(i, j) for n in (1, 2, 3) for i, j in ((n, 0),(n+4, 4))],
                                 reps, 93013)
        for index, metric in enumerate(names):
            pos = slice(2*index, 2*index+2)
            rows.append(dict(source=source, metric=metric, short_n=int(data[:,0].sum()),
                             long_n=int(data[:,4].sum()), users=len(data),
                             **summarize_contrast(point[pos], draws[:,pos])))
    return rows


def wilson(success, total):
    z = norm.ppf(.975)
    rate = success / total
    center = (rate + z*z/(2*total))/(1+z*z/total)
    radius = z*sqrt(rate*(1-rate)/total + z*z/(4*total*total))/(1+z*z/total)
    return center-radius, center+radius


def simulate_power(values, n, lift, reps=800):
    rng = np.random.default_rng(8318 + n)
    rejects = 0
    for _ in range(reps):
        a = rng.choice(values, n)
        b = rng.choice(values, n) * (1 + lift)
        terms = np.array([a.var(ddof=1), b.var(ddof=1)]) / n
        variance = terms.sum()
        if variance:
            df = variance**2 / (terms @ terms / (n-1))
            rejects += abs(b.mean()-a.mean()) > t.ppf(.975, df) * sqrt(variance)
    low, high = wilson(rejects, reps)
    return dict(per_arm=n, relative_lift=lift, trials=reps, rejection_rate=rejects/reps, lo=low, hi=high)


def power_plan(outcomes):
    baseline, followup, observed_return = np.asarray(outcomes, dtype=float)[:, 1:].T
    mean = followup.mean()
    sd = followup.std(ddof=1)
    correlation = np.corrcoef(baseline, followup)[0, 1]
    observed_d7 = observed_return.mean()
    # One-sided noninferiority guardrail, true difference 0, desired margin 1 pp.
    d7_n = ceil(2 * observed_d7*(1-observed_d7) * (norm.ppf(.95)+norm.ppf(.80))**2/.01**2)
    table = []
    for lift in (.01, .02, .03, .05, .08, .10):
        absolute = mean * lift
        for target in (.80, .90):
            n = ceil(2 * sd**2 * (norm.ppf(.975)+norm.ppf(target))**2 / absolute**2)
            table.append(dict(relative_lift=lift, target_power=target, absolute_seconds=float(absolute),
                              watch_per_arm=n, d7_per_arm_80=d7_n,
                              larger_requirement=max(n,d7_n)))
    planned = next(row["watch_per_arm"] for row in table
                   if row["relative_lift"] == .05 and row["target_power"] == .80)
    calibration = [simulate_power(followup, n, lift)
                   for n in (500, 2000, 5000, planned) for lift in (0., .05)]
    parameters = dict(observed_users=len(followup), mean_seconds=float(mean), sd_seconds=float(sd),
                      share_zero=float(np.mean(followup == 0)), baseline_correlation=float(correlation),
                      observed_d7=float(observed_d7), d7_margin=.01)
    return table, calibration, parameters


def inference(windows, bundles, planning, cohorts, reps):
    power, simulations, parameters = power_plan(planning)
    for row in cohorts:
        row["lo"], row["hi"] = wilson(row["returned"], row["users"])
    return dict(windows=window_statistics(windows, reps), bundles=bundle_statistics(bundles, reps),
                power=power, power_calibration=simulations, planning=parameters)
