import json
import unittest

import duckdb
import numpy as np

from pipeline import EVENT_COLUMNS, ROOT
from statistics_lab import clustered, summarize_contrast, wilson


class SQLTests(unittest.TestCase):
    def setUp(self):
        self.con = duckdb.connect()
        self.addCleanup(self.con.close)
        schema = ", ".join(f"{c} BIGINT" for c in EVENT_COLUMNS)
        self.con.execute(f"CREATE TABLE raw_impression ({schema}, source VARCHAR)")

    def event(self, user, day, unix, watch, duration=15000, tab=1, source="standard"):
        values = dict(user_id=user, video_id=9, date=day, time_ms=unix, tab=tab,
                      play_time_ms=watch, duration_ms=duration, is_rand=int(source=="random"))
        params = [values.get(key, 0) for key in EVENT_COLUMNS] + [source]
        self.con.execute("INSERT INTO raw_impression VALUES (" + ",".join("?" * len(params)) + ")", params)

    def model(self):
        self.con.execute((ROOT/"sql/model.sql").read_text())

    def query(self, name):
        return self.con.execute((ROOT/"sql"/f"{name}.sql").read_text()).fetchall()

    def test_exact_duplicates_removed_but_ambiguous_timestamp_kept(self):
        self.event(1, 20220422, 55, 0)
        self.event(1, 20220422, 55, 0)
        self.event(1, 20220422, 55, 140000)
        self.event(1, 20220422, 58, 1000, duration=0)
        self.model()
        found = self.con.execute("SELECT watch_120, completed FROM impression ORDER BY watch_120").fetchall()
        self.assertEqual(found, [(0., 0), (1., None), (120., 1)])

    def test_full_join_keeps_one_window_cells_and_reconciles(self):
        self.event(1, 20220422, 1, 10000)
        self.event(2, 20220422, 2, 20000, duration=45000)
        self.event(1, 20220502, 3, 12000)
        self.event(2, 20220502, 4, 24000, duration=100000)
        self.model()
        rows = [row for row in self.query("decomposition") if row[1] == "duration"]
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertAlmostEqual(sum(row[-4:-1]), row[-1])
        self.assertAlmostEqual(sum(row[-1] for row in rows), 3.)
        self.assertAlmostEqual(sum(row[-2] for row in rows), 2.)

    def test_cohort_maturity_same_day_duplicates_and_exact_return(self):
        self.event(1, 20220422, 1, 2000)
        self.event(1, 20220422, 2, 2000)
        self.event(1, 20220423, 3, 3000)
        self.event(2, 20220422, 4, 3000)
        self.event(2, 20220429, 5, 4000)
        self.event(3, 20220428, 6, 4000)
        self.event(3, 20220429, 7, 4000, source="random")
        self.model()
        self.assertEqual([(r[1], r[2], r[3]) for r in self.query("cohorts")],
                         [(1, 2, 1), (7, 2, 1), (1, 1, 0)])

    def test_planning_left_join_retains_inactive_users(self):
        self.event(1, 20220422, 1, 2000)
        self.event(2, 20220422, 2, 3000)
        self.event(2, 20220508, 3, 4000)
        self.event(3, 20220508, 4, 9000)
        self.model()
        self.assertEqual(self.query("planning"), [(1, 2., 0., 0), (2, 3., 4., 1)])


class InferenceTests(unittest.TestCase):
    def test_common_user_bootstrap_preserves_perfect_pairing(self):
        data = np.array([[1, 1, 5, 8], [2, 2, 20, 26], [4, 4, 60, 72]], dtype=float)
        point, draws = clustered(data, [(2,0),(3,1)], 100, 12)
        summary = summarize_contrast(point, draws)
        for key in ("delta","lo","hi"):
            self.assertAlmostEqual(summary[key], 3.)

    def test_wilson_at_zero_and_one(self):
        low, high = wilson(0, 10)
        self.assertAlmostEqual(low, 0.)
        self.assertGreater(high, 0.)
        low, high = wilson(10, 10)
        self.assertLess(low, 1.)
        self.assertAlmostEqual(high, 1.)

    def test_published_decomposition_equal_to_window_delta(self):
        path = ROOT/"results/study.json"
        study = json.loads(path.read_text())
        for source in ("standard","random"):
            delta = next(r["delta"] for r in study["windows"]
                         if r["source"] == source and r["metric"] == "watch_120")
            for spec in ("surface","duration","surface × duration"):
                subset = [r for r in study["decomposition"]
                          if r["source"] == source and r["spec"] == spec]
                total = sum(sum(row[k] for k in ("mix","within","support")) for row in subset)
                self.assertAlmostEqual(delta, total, places=10)
        self.assertTrue(all(r["catalog_misses"] == 0 for r in study["quality"]))
        self.assertTrue(all(r["returned"] <= r["users"] for r in study["cohorts"]))


if __name__ == "__main__":
    unittest.main()
