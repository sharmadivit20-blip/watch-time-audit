# Watch Time Audit

A short-video feed's mean watch time can stay flat while recurring viewers watch less. This project uses public Kuaishou behavioral logs to diagnose a metric change, compare watch time with completion, and size a follow-up user-randomized test.

**What the logs show.** Standard capped watch time fell **0.08 seconds per recorded impression** between two seven-day windows (95% interval −0.35 to +0.21). Among users observed in both weeks, equal-weighted watch time fell **0.75 seconds** (−1.15 to −0.36). For random inserts on the most common recorded tab, 30–60 second videos earned about **1.96 more seconds** than videos up to 15 seconds, with completion **6.64 percentage points lower**. The results describe the released catalog and dates. The proposed experiment is synthetic planning.

- [Read the research report](docs/REPORT.md)
- [Inspect the analytical schema and metric contracts](docs/SCHEMA.md)
- [Review candidate ideas and analysis design](docs/DESIGN.md)
- [Read the adversarial review and experiment decision rule](docs/REVIEW.md)
- [Open the interactive application](https://sharmadivit20-blip.github.io/watch-time-audit/) or download `index.html`.

## Reproduce

Python 3.12, DuckDB, NumPy and SciPy. The first run downloads a roughly 47 MB archive and checks its SHA-256. Leave 1 GB of working disk available for the extracted CSVs and local mart.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 python pipeline.py
python build_app.py
python -m unittest -v
python -m http.server 8000
```

For an existing official archive, use `python pipeline.py --archive /path/to/KuaiRand-Pure.tar.gz`. Open [localhost:8000](http://localhost:8000) or double-click the generated HTML. The interface runs without a server or JavaScript dependencies after build.

The browser tests require Node 20+ and Chromium.

```sh
npm install --no-save --package-lock=false playwright@1.58.2
npx playwright install chromium
node app/browser-test.cjs
```

Set `APP_URL` to check a hosted build or `CHROMIUM_EXECUTABLE` to point to an existing binary.

## From event to decision

| Stage | Evidence |
|---|---|
| Verify and import | [Pipeline](pipeline.py) pins the original release and verifies counts, date ranges, flags and catalog keys. |
| Model events and cohorts | [Model SQL](sql/model.sql), [exact-return query](sql/cohorts.sql), and [observed growth components](sql/persistence.sql). |
| Diagnose the watch delta | [Symmetric decomposition](sql/decomposition.sql), [deduplication check](results/dedup_check.csv) and [clustered window contrasts](results/windows.csv). |
| Inspect metric trade-offs | [Duration SQL](sql/random_bundle.sql) and [bundle outcomes](results/bundles.csv). |
| Plan a test | [User-level sizing input](sql/planning.sql), [power code](statistics_lab.py), [sizing](results/power.csv) and [synthetic calibration](results/power_calibration.csv). |
| Validate | [SQL and statistical tests](test_study.py) and [browser interaction test](app/browser-test.cjs). |

Data source: Gao et al., [KuaiRand-Pure, Zenodo DOI 10.5281/zenodo.10439422](https://doi.org/10.5281/zenodo.10439422). The repository includes aggregate results. Raw data is obtained from the authors' release.
