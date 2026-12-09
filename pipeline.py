"""Build the DuckDB analytical mart and publish aggregate-only results."""
import argparse
import csv
import hashlib
import json
import shutil
import tarfile
from pathlib import Path
from urllib.request import urlopen

import duckdb

from statistics_lab import inference

ROOT = Path(__file__).resolve().parent
URL = "https://zenodo.org/records/10439422/files/KuaiRand-Pure.tar.gz"
SHA = "c814bf6f3624c0cfae83c57de3df26b2ed206e5c57bab4c4dcbfabbabe20cbf0"
FILES = {
    "log_standard_4_08_to_4_21_pure.csv": ("standard", 1141112, 20220409, 20220421),
    "log_standard_4_22_to_5_08_pure.csv": ("standard", 295497, 20220422, 20220508),
    "log_random_4_22_to_5_08_pure.csv": ("random", 1186059, 20220422, 20220508),
}
EVENT_COLUMNS = (
    "user_id video_id date hourmin time_ms is_click is_like is_follow is_comment "
    "is_forward is_hate long_view play_time_ms duration_ms profile_stay_time "
    "comment_stay_time is_profile_enter is_rand tab"
).split()


def hash_file(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def stage(archive, directory):
    if not archive.exists():
        archive.parent.mkdir(parents=True, exist_ok=True)
        partial = archive.with_suffix(".part")
        with urlopen(URL, timeout=120) as response, partial.open("wb") as file:
            shutil.copyfileobj(response, file)
        if hash_file(partial) != SHA:
            raise ValueError("Downloaded archive failed the SHA-256 check")
        partial.replace(archive)
    if hash_file(archive) != SHA:
        raise ValueError("Input archive failed the SHA-256 check")
    directory.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        for name in (*FILES, "video_features_basic_pure.csv"):
            with tar.extractfile("KuaiRand-Pure/data/" + name) as source:
                with (directory / name).open("wb") as file:
                    shutil.copyfileobj(source, file)


def read_query(con, query, parameters=None):
    cur = con.execute(query, parameters or [])
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row)) for row in cur.fetchall()]


def ingest(con, folder):
    spec = "{" + ", ".join(f"'{c}': 'BIGINT'" for c in EVENT_COLUMNS) + "}"
    projection = ", ".join(EVENT_COLUMNS)
    schema = ", ".join(f"{c} BIGINT" for c in EVENT_COLUMNS)
    con.execute(f"CREATE TABLE raw_impression ({schema}, source VARCHAR)")
    checks = []
    for name, (source, rows, start, last) in FILES.items():
        path = folder / name
        with path.open() as file:
            if file.readline().strip().split(",") != EVENT_COLUMNS:
                raise ValueError(f"Unexpected header in {name}")
        con.execute(f"CREATE OR REPLACE TEMP TABLE incoming AS SELECT {projection}, ? AS source "
                    f"FROM read_csv(?, columns={spec}, header=true)", [source, str(path)])
        nulls = " OR ".join(f"{c} IS NULL" for c in EVENT_COLUMNS)
        actual = con.execute(f"""
            SELECT count(*), min(date), max(date),
                   count(*) FILTER (WHERE {nulls} OR is_rand != ? OR tab NOT BETWEEN 0 AND 14
                      OR play_time_ms < 0 OR duration_ms < 0 OR user_id < 0 OR video_id < 0
                      OR is_like NOT BETWEEN 0 AND 1 OR is_follow NOT BETWEEN 0 AND 1
                      OR is_comment NOT BETWEEN 0 AND 1 OR is_forward NOT BETWEEN 0 AND 1)
            FROM incoming
        """, [int(source == "random")]).fetchone()
        if actual != (rows, start, last, 0):
            raise ValueError(f"Input contract violation for {name}: {actual}")
        con.execute("INSERT INTO raw_impression SELECT * FROM incoming")
        checks.append({"file": name, "sha256": hash_file(path), "input_rows": rows,
                       "first_date": start, "last_date": last})
    con.execute("""CREATE TABLE video_catalog AS SELECT video_id::BIGINT AS video_id
                FROM read_csv_auto(?)""", [str(folder / "video_features_basic_pure.csv")])
    unique, total = con.execute("SELECT count(DISTINCT video_id), count(*) FROM video_catalog").fetchone()
    if unique != total:
        raise ValueError("Video dimension contains null or duplicate keys")
    return checks


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def build(archive, scratch, out, bootstrap):
    stage(archive, scratch)
    out.mkdir(parents=True, exist_ok=True)
    temp_database = scratch / "mart.built.duckdb"
    temp_database.unlink(missing_ok=True)
    with duckdb.connect(str(temp_database)) as con:
        con.execute("SET threads=1")
        source_checks = ingest(con, scratch)
        con.execute((ROOT / "sql/model.sql").read_text())
        checks = read_query(con, """
            SELECT source, count(*) AS retained_events, count(DISTINCT user_id) AS users,
                   count(*) FILTER (WHERE duration_ms = 0) AS unknown_duration,
                   count(*) FILTER (WHERE v.video_id IS NULL) AS catalog_misses,
                   count(*) - count(DISTINCT (user_id, i.video_id, time_ms, tab)) AS key_collisions
            FROM impression i LEFT JOIN video_catalog v USING (video_id)
            GROUP BY source ORDER BY source
        """)
        for row in checks:
            raw_count = con.execute("SELECT count(*) FROM raw_impression WHERE source = ?", [row["source"]]).fetchone()[0]
            row["exact_duplicates_removed"] = raw_count - row["retained_events"]
        result = {}
        for name in ("daily", "decomposition", "cohorts", "persistence"):
            rows = read_query(con, (ROOT / f"sql/{name}.sql").read_text())
            result[name] = rows
        def query(name):
            return con.execute((ROOT / f"sql/{name}.sql").read_text()).fetchall()
        result.update(inference(query("window_users"), query("random_bundle"), query("planning"),
                                result["cohorts"], bootstrap))
        result["quality"] = checks
        result["dedup_check"] = read_query(con, """
            WITH raw AS (
                SELECT source,
                       CASE WHEN date BETWEEN 20220422 AND 20220428 THEN 'early'
                            WHEN date BETWEEN 20220502 AND 20220508 THEN 'late' END AS period,
                       count(*) AS raw_rows, avg(least(play_time_ms,120000))/1000 AS raw_watch
                FROM raw_impression GROUP BY source, period
            ), clean AS (
                SELECT source, comparison, count(*) AS clean_rows, avg(watch_120) AS clean_watch
                FROM impression GROUP BY source, comparison
            )
            SELECT raw.*, clean_rows, clean_watch FROM raw
            JOIN clean ON raw.source = clean.source AND raw.period = clean.comparison
            ORDER BY raw.source, raw.period
        """)
        result["provenance"] = {"archive_sha256": SHA, "source": URL, "files": source_checks,
                                "duckdb": duckdb.__version__, "bootstrap_reps": bootstrap}
        for name in ("daily", "decomposition", "cohorts", "persistence",
                     "windows", "bundles", "power", "power_calibration", "quality", "dedup_check"):
            write_csv(out / f"{name}.csv", result[name])
        con.execute("DROP TABLE raw_impression")
    temp_database.replace(scratch / "mart.duckdb")
    (out / "study.json").write_text(json.dumps(result, default=str, allow_nan=False), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("data/KuaiRand-Pure.tar.gz"))
    parser.add_argument("--scratch", type=Path, default=Path("data/work"))
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    parser.add_argument("--bootstrap", type=int, default=2000)
    args = parser.parse_args()
    if args.bootstrap < 100:
        parser.error("use at least 100 bootstrap iterations")
    result = build(args.archive, args.scratch, args.out, args.bootstrap)
    print(json.dumps({"quality": result["quality"], "planning": result["planning"]}, indent=2))


if __name__ == "__main__":
    main()
