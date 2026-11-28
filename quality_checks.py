#!/usr/bin/env python3
"""quality_checks.py -- Phase 2, section 4: the five data-quality checks.

Runs the professor's manual five checks against BOTH a raw (messy) dataset and
a cleaned dataset, independently, and emits a proof table + JSON:

    python3 quality_checks.py [--raw data/messy] [--clean data/cleaned]
                              [--out data/quality_checks.json]

The five rules (Phase 2 manual, section 4):
  1. No duplicate IDs (unique PKs; activity also checked on its natural grain).
  2. Assessment weights must sum to 100 per course offering.
  3. Scores within limits (0..100), stress/mood within 1..5, prior_gpa <= 4.
  4. Valid date sequences (no submission before its due date); EU-format
     date evidence counted for the cleaner's S3 rule.
  5. Future/ungraded work must be blank or absent, never 0 (live term 2026A).

Due-date convention (mirrors gen/grades.py):
    due = term_start + (week_due - 1) * 7 + 4 days   (Friday of the due week)

This is a measuring tool, not an assert: every check is reported whether it
passes or fails. Run on DuckDB so the big joins (activity 3.4M rows,
attendance 880k) stay fast. Deterministic output (fixed orderings, no NaN).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb

# ----------------------------------------------------------------------------
# Configuration (frozen by SCHEMA.md / data/context.json)
# ----------------------------------------------------------------------------

LIVE_TERM = "2026A"      # current term per data/context.json
LIVE_WEEK = 8            # term frozen as-of end of week 8
EU_DATE_RE = r"^\s*\d{1,2}/\d{1,2}/\d{4}\s*$"
ISO_DATE_RE = r"^\s*\d{4}-\d{2}-\d{2}\s*$"

# Primary keys per SCHEMA.md ("FROZEN exact headers" + grain column).
# wellbeing has no surrogate key: its grain is student x DAY.
TABLES = [
    "students", "instructors", "modules", "terms", "course_offerings",
    "enrollments", "lectures", "attendance", "assessments", "submissions",
    "activity", "wellbeing",
]
PKS = {
    "students": ["student_id"],
    "instructors": ["instructor_id"],
    "modules": ["module_code"],
    "terms": ["term_id"],
    "course_offerings": ["offering_id"],
    "enrollments": ["enrollment_id"],
    "lectures": ["lecture_id"],
    "attendance": ["attendance_id"],
    "assessments": ["assessment_id"],
    "submissions": ["submission_id"],
    "activity": ["activity_id"],
    "wellbeing": ["student_id", "date"],
}
# activity PK is activity_id, but ALSO check the natural grain (SCHEMA: one row
# = student x offering x DAY). Mess block 5 plants duplicates here. The same
# block plants conflicting duplicate SUBMISSIONS at grain (student, item) under
# new submission_ids, so submissions gets a natural-grain check too.
NATURAL_GRAIN = {
    "activity": ["student_id", "offering_id", "date"],
    "submissions": ["student_id", "assessment_id"],
}

# All columns that hold dates (for the EU-format / S3 evidence count).
DATE_COLS = {
    "terms": ["start_date", "end_date"],
    "enrollments": ["registered_on", "unregistered_on"],
    "lectures": ["date"],
    "submissions": ["submitted_on"],
    "activity": ["date"],
    "wellbeing": ["date"],
}

CHECK_NAMES = {
    1: "Unique IDs",
    2: "Weights = 100 per course",
    3: "Scores within limits",
    4: "Valid date sequences",
    5: "Ungraded = blank, not 0",
}

CHECK_NOTES = {
    1: "PKs per SCHEMA.md; activity PK is activity_id AND its natural grain "
       "(student_id, offering_id, date); wellbeing PK is (student_id, date) "
       "(no surrogate); submissions also checked on natural grain "
       "(student_id, assessment_id) because mess block 5 plants conflicting "
       "duplicates under new submission_ids. Cleaning rule S5 dedups.",
    2: "Sum of assessments.weight_pct must equal 100 per offering. The raw "
       "dataset is allowed to fail here pre-Phase-B; the check must be a pass "
       "after regeneration.",
    3: "score<0 and score>100 (the planted 999s) are violations; score=0 is "
       "kept-but-tail per policy S4 (a zero is a real thing a student can "
       "earn) and NULLs are reported separately. stress_level and mood must "
       "be within 1-5 (S4); prior_gpa within 0-4 (S4).",
    4: "Due date = term_start + 7x(week_due-1) + 4 days (Friday of the due "
       "week), mirroring gen/grades.py. A submission dated before its due "
       "date is a violation. EU-format DD/MM/YYYY values in date columns are "
       "counted as day>12 evidence for cleaner rule S3.",
    5: "Live term 2026A (frozen as-of week 8, per data/context.json). Items "
       "with week_due > 8 that already carry a score are violations: future "
       "work must be blank or absent, never 0 (it would unfairly drop the "
       "student's running average).",
}


# ----------------------------------------------------------------------------
# DuckDB helpers
# ----------------------------------------------------------------------------

def setup_macros(con: duckdb.DuckDBPyConnection) -> None:
    """Normalize garbage tokens ('n/a', '-', 'NULL', ...) to real NULLs."""
    con.execute(
        """
        CREATE MACRO nz(v) AS (
            CASE
                WHEN v IS NULL THEN NULL
                WHEN trim(v) IN ('', 'NULL', 'null', 'Null', 'N/A', 'n/a',
                                 'NA', 'na', '-', '--', '?') THEN NULL
                ELSE trim(v)
            END
        )
        """
    )
    # Parse a date value that may be ISO (YYYY-MM-DD) or EU (DD/MM/YYYY).
    # Anything else (garbage, ambiguous, blank) -> NULL.
    con.execute(
        f"""
        CREATE MACRO pdate(v) AS (
            CASE
                WHEN v IS NULL THEN NULL
                WHEN regexp_full_match(v, '{ISO_DATE_RE}')
                    THEN TRY_CAST(v AS DATE)
                WHEN regexp_full_match(v, '{EU_DATE_RE}')
                    THEN TRY_CAST(strptime(v, '%d/%m/%Y') AS DATE)
                ELSE NULL
            END
        )
        """
    )


def load_dataset(con: duckdb.DuckDBPyConnection, directory: Path) -> None:
    """Load all 12 CSVs of one dataset into DuckDB tables (all VARCHAR).

    Prefers the plain .csv; falls back to the committed .csv.gz (identical data).
    """
    for table in TABLES:
        path = directory / f"{table}.csv"
        if not path.exists():
            path = directory / f"{table}.csv.gz"
        if not path.exists():
            raise FileNotFoundError(f"missing CSV: {directory / (table + '.csv[.gz]')}")
        con.execute(
            f"""
            CREATE TABLE "{table}" AS
            SELECT * FROM read_csv('{path.as_posix()}',
                                   header = true, all_varchar = true)
            """
        )


def key_expr(cols: list[str]) -> str:
    """Composite key expression; any NULL component makes the key NULL."""
    parts = [f'nz("{c}")' for c in cols]
    cond = " AND ".join(f"{p} IS NOT NULL" for p in parts)
    concat = "||'|'||".join(parts)
    return f"CASE WHEN {cond} THEN {concat} ELSE NULL END"


# ----------------------------------------------------------------------------
# The five checks
# ----------------------------------------------------------------------------

def check1_unique_ids(con: duckdb.DuckDBPyConnection) -> dict:
    """Rows, distinct PKs and duplicate count per table (PKs per SCHEMA)."""
    tables_out = []
    for table in TABLES:
        entry = {"table": table}
        pk_cols = PKS[table]
        n_rows, n_keyed, n_distinct = con.execute(
            f"""
            SELECT count(*) AS n_rows,
                   count({key_expr(pk_cols)}) AS n_keyed,
                   count(DISTINCT {key_expr(pk_cols)}) AS n_distinct
            FROM "{table}"
            """
        ).fetchone()
        entry.update(
            pk=pk_cols,
            rows=int(n_rows),
            distinct_pks=int(n_distinct),
            null_pk_rows=int(n_rows - n_keyed),
            duplicate_rows=int(n_keyed - n_distinct),
        )
        grain_cols = NATURAL_GRAIN.get(table)
        if grain_cols:
            grain_distinct = int(con.execute(
                f"""
                SELECT count(DISTINCT {key_expr(grain_cols)})
                FROM "{table}"
                """
            ).fetchone()[0])
            keyed = n_rows - entry["null_pk_rows"]
            entry["natural_grain"] = {
                "columns": grain_cols,
                "distinct": grain_distinct,
                "duplicate_rows": int(keyed - grain_distinct),
            }
        tables_out.append(entry)

    def violations(e: dict) -> int:
        v = e["duplicate_rows"]
        if "natural_grain" in e:
            v += e["natural_grain"]["duplicate_rows"]
        return v

    total = sum(violations(e) for e in tables_out)
    return {
        "tables": tables_out,
        "total_duplicate_rows": int(total),
        "passed": total == 0,
    }


def check2_weights(con: duckdb.DuckDBPyConnection) -> dict:
    """Per offering: sum(weight_pct) must equal 100."""
    con.execute(
        """
        SELECT nz(offering_id) AS oid, count(*) AS n_items,
               sum(TRY_CAST(weight_pct AS DOUBLE)) AS wsum
        FROM assessments
        GROUP BY 1
        """
    )
    rows = con.fetchall()
    failing, passing = [], 0
    for oid, n_items, wsum in rows:
        wsum = round(float(wsum), 6) if wsum is not None else None
        if wsum is None or abs(wsum - 100.0) > 1e-6:
            failing.append({"offering_id": oid, "n_items": int(n_items),
                            "weight_sum": wsum})
        else:
            passing += 1
    failing.sort(key=lambda r: (r["offering_id"] or ""))
    return {
        "offerings": len(rows),
        "passing_offerings": passing,
        "failing_offerings": len(failing),
        "failing": failing,
        "passed": len(failing) == 0,
    }


def check3_score_ranges(con: duckdb.DuckDBPyConnection) -> dict:
    """Scores 0..100; stress/mood 1..5; prior_gpa 0..4."""
    con.execute(
        """
        SELECT
          count(*) FILTER (WHERE TRY_CAST(nz(score) AS DOUBLE) < 0),
          count(*) FILTER (WHERE TRY_CAST(nz(score) AS DOUBLE) > 100),
          count(*) FILTER (WHERE TRY_CAST(nz(score) AS DOUBLE) = 0),
          count(*) FILTER (WHERE nz(score) IS NULL),
          count(*) FILTER (WHERE nz(score) IS NOT NULL
                            AND TRY_CAST(nz(score) AS DOUBLE) IS NULL),
          count(*)
        FROM submissions
        """
    )
    neg, over, zero, blank, unparsable, n_rows = (
        int(x) for x in con.fetchall()[0]
    )

    con.execute(
        """
        SELECT
          count(*) FILTER (WHERE TRY_CAST(nz(stress_level) AS DOUBLE) < 1
                            OR TRY_CAST(nz(stress_level) AS DOUBLE) > 5),
          count(*) FILTER (WHERE nz(stress_level) IS NULL),
          count(*) FILTER (WHERE TRY_CAST(nz(mood) AS DOUBLE) < 1
                            OR TRY_CAST(nz(mood) AS DOUBLE) > 5),
          count(*) FILTER (WHERE nz(mood) IS NULL),
          count(*)
        FROM wellbeing
        """
    )
    stress_bad, stress_null, mood_bad, mood_null, wb_rows = (
        int(x) for x in con.fetchall()[0]
    )

    con.execute(
        """
        SELECT
          count(*) FILTER (WHERE TRY_CAST(nz(prior_gpa) AS DOUBLE) > 4),
          count(*) FILTER (WHERE TRY_CAST(nz(prior_gpa) AS DOUBLE) < 0),
          count(*) FILTER (WHERE nz(prior_gpa) IS NULL),
          count(*)
        FROM students
        """
    )
    gpa_over, gpa_neg, gpa_null, st_rows = (int(x) for x in con.fetchall()[0])

    violations = neg + over + stress_bad + mood_bad + gpa_over + gpa_neg
    return {
        "submissions": {
            "rows": n_rows,
            "score_negative": neg,
            "score_over_100": over,
            "score_zero_kept": zero,       # kept-but-tail per policy S4
            "score_null_blank": blank,     # real NULL (MNAR / future work)
            "score_unparsable": unparsable,  # garbage tokens in raw
        },
        "wellbeing": {
            "rows": wb_rows,
            "stress_out_of_1_5": stress_bad,
            "stress_null": stress_null,
            "mood_out_of_1_5": mood_bad,
            "mood_null": mood_null,
        },
        "students": {
            "rows": st_rows,
            "prior_gpa_over_4": gpa_over,
            "prior_gpa_negative": gpa_neg,
            "prior_gpa_null": gpa_null,
        },
        "total_violations": int(violations),
        "passed": violations == 0,
    }


def check4_date_sequences(con: duckdb.DuckDBPyConnection) -> dict:
    """No submission earlier than its due date; EU-format date evidence."""
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE sub_due AS
        SELECT
            nz(s.student_id) AS student_id,
            s.assessment_id AS assessment_id,
            nz(s.submitted_on) AS submitted_raw,
            pdate(nz(s.submitted_on)) AS submitted,
            TRY_CAST(a.week_due AS INTEGER) AS week_due,
            TRY_CAST(t.start_date AS DATE)
                + ((TRY_CAST(a.week_due AS INTEGER) - 1) * 7 + 4) AS due_date
        FROM submissions s
        LEFT JOIN assessments a ON s.assessment_id = a.assessment_id
        LEFT JOIN course_offerings o ON a.offering_id = o.offering_id
        LEFT JOIN terms t ON o.term_id = t.term_id
        """
    )
    n_rows, evaluable, violations, unparsed_dates, blank_dates, unjoinable = (
        int(x) for x in con.execute(
            """
            SELECT
              count(*),
              count(*) FILTER (WHERE submitted IS NOT NULL AND due_date IS NOT NULL),
              count(*) FILTER (WHERE submitted IS NOT NULL AND due_date IS NOT NULL
                                AND submitted < due_date),
              count(*) FILTER (WHERE submitted IS NULL AND submitted_raw IS NOT NULL),
              count(*) FILTER (WHERE submitted IS NULL AND submitted_raw IS NULL),
              count(*) FILTER (WHERE assessment_id IS NULL OR due_date IS NULL)
            FROM sub_due
            """
        ).fetchone()
    )

    con.execute(
        """
        SELECT student_id, assessment_id, submitted_raw, due_date
        FROM sub_due
        WHERE submitted IS NOT NULL AND due_date IS NOT NULL
          AND submitted < due_date
        ORDER BY student_id, assessment_id
        LIMIT 5
        """
    )
    examples = [
        {"student": s, "assessment": a, "submitted": str(sub), "due": str(due)}
        for s, a, sub, due in con.fetchall()
    ]

    # EU-format evidence in every date column (cleaner's S3 concern).
    eu = {}
    for table, cols in DATE_COLS.items():
        for col in cols:
            slash, evidence = con.execute(
                f"""
                SELECT
                  count(*) FILTER (WHERE regexp_full_match(nz("{col}"),
                                                           '{EU_DATE_RE}')),
                  count(*) FILTER (
                    WHERE regexp_full_match(nz("{col}"), '{EU_DATE_RE}')
                      AND TRY_CAST(
                            regexp_extract(nz("{col}"), '^(\\d{{1,2}})/', 1)
                            AS INTEGER) > 12)
                FROM "{table}"
                """
            ).fetchone()
            slash, evidence = int(slash), int(evidence)
            if slash or evidence:
                eu[f"{table}.{col}"] = {
                    "slash_format_values": slash,
                    "day_gt12_evidence": evidence,
                }
    eu_total = sum(v["slash_format_values"] for v in eu.values())

    return {
        "submissions": n_rows,
        "evaluable": evaluable,
        "before_due_violations": violations,
        "examples": examples,
        "unparsed_dates": unparsed_dates,
        "blank_dates": blank_dates,
        "unjoinable_rows": unjoinable,
        "eu_format_dates": {
            "columns": eu,
            "total_slash_format_values": eu_total,
        },
        "passed": violations == 0,
    }


def check5_ungraded(con: duckdb.DuckDBPyConnection) -> dict:
    """Live term: future (week_due > LIVE_WEEK) work must be blank, never 0."""
    # Plain equality on the FK: a garbage token ('n/a', ...) cannot match a
    # real assessment_id, so it simply fails to join and counts as unjoinable.
    # (nz() on join keys also triggers a 20s nested-loop plan in DuckDB.)
    con.execute(
        f"""
        CREATE OR REPLACE TEMP TABLE live AS
        SELECT
            TRY_CAST(nz(s.score) AS DOUBLE) AS score,
            TRY_CAST(a.week_due AS INTEGER) AS week_due
        FROM submissions s
        JOIN assessments a ON s.assessment_id = a.assessment_id
        JOIN course_offerings o ON a.offering_id = o.offering_id
        WHERE o.term_id = '{LIVE_TERM}'
        """
    )
    con.execute(
        f"""
        SELECT
          count(*),
          count(*) FILTER (WHERE score = 0),
          count(*) FILTER (WHERE score IS NULL),
          count(*) FILTER (WHERE week_due > {LIVE_WEEK} AND score IS NOT NULL),
          count(*) FILTER (WHERE week_due > {LIVE_WEEK} AND score IS NULL),
          count(*) FILTER (WHERE week_due <= {LIVE_WEEK} AND score IS NULL)
        FROM live
        """
    )
    n_rows, zero, null, fut_scored, fut_blank, past_blank = (
        int(x) for x in con.fetchall()[0]
    )

    con.execute(
        """
        SELECT count(*) FROM submissions s
        LEFT JOIN assessments a ON s.assessment_id = a.assessment_id
        LEFT JOIN course_offerings o ON a.offering_id = o.offering_id
        WHERE o.term_id IS NULL OR o.term_id != ?
        """,
        [LIVE_TERM],
    )
    unjoinable = int(con.fetchall()[0][0])

    return {
        "term": LIVE_TERM,
        "frozen_week": LIVE_WEEK,
        "live_submissions": n_rows,
        "score_zero": zero,
        "score_null": null,
        "future_items_scored": fut_scored,   # violations of the manual rule
        "future_items_blank": fut_blank,
        "past_items_blank": past_blank,      # MNAR / garbage, not a rule break
        "unjoinable_or_other_terms": unjoinable,
        "passed": fut_scored == 0,
    }


def run_checks(directory: Path) -> dict:
    con = duckdb.connect(":memory:")
    try:
        setup_macros(con)
        load_dataset(con, directory)
        return {
            "check1": check1_unique_ids(con),
            "check2": check2_weights(con),
            "check3": check3_score_ranges(con),
            "check4": check4_date_sequences(con),
            "check5": check5_ungraded(con),
        }
    finally:
        con.close()


# ----------------------------------------------------------------------------
# Output
# ----------------------------------------------------------------------------

def build_summary(raw: dict, clean: dict) -> list[dict]:
    return [
        {
            "check": i,
            "name": CHECK_NAMES[i],
            "raw_passed": bool(raw[f"check{i}"]["passed"]),
            "cleaned_passed": bool(clean[f"check{i}"]["passed"]),
            "note": CHECK_NOTES[i],
        }
        for i in range(1, 6)
    ]


def fmt_result(check: dict) -> str:
    """One-line human verdict for a check dict."""
    if not check["passed"]:
        if "total_duplicate_rows" in check:
            return f"FAIL ({check['total_duplicate_rows']:,} duplicate rows)"
        if "failing_offerings" in check:
            fails = check["failing"]
            sample = ", ".join(
                f"{f['offering_id']}={f['weight_sum']:g}"
                for f in fails[:3]
            )
            more = f", +{len(fails) - 3} more" if len(fails) > 3 else ""
            return f"FAIL ({len(fails)} offerings: {sample}{more})"
        if "total_violations" in check:
            return f"FAIL ({check['total_violations']:,} violations)"
        if "before_due_violations" in check:
            return (f"FAIL ({check['before_due_violations']:,} submitted "
                    f"before due)")
        if "future_items_scored" in check:
            return (f"FAIL ({check['future_items_scored']:,} future items "
                    f"already scored)")
    if "total_duplicate_rows" in check:
        return "PASS (0 duplicates)"
    if "failing_offerings" in check:
        return f"PASS ({check['offerings']} offerings all sum to 100)"
    if "total_violations" in check:
        return "PASS (0 violations)"
    if "before_due_violations" in check:
        return "PASS (all submissions on/after due date)"
    if "future_items_scored" in check:
        return "PASS (future work is blank)"
    return "PASS"


def print_report(raw: dict, clean: dict, out_path: Path,
                 raw_dir: Path, clean_dir: Path) -> None:
    print()
    print("PHASE 2 - DATA QUALITY CHECKS (manual section 4)")
    print(f"  raw     = {raw_dir}")
    print(f"  cleaned = {clean_dir}")
    print()
    print(f"{'#':<2} {'Check':<26} {'Raw':<46} {'Cleaned'}")
    print("-" * 120)
    for i in range(1, 6):
        print(f"{i:<2} {CHECK_NAMES[i]:<26} "
              f"{fmt_result(raw[f'check{i}']):<46} "
              f"{fmt_result(clean[f'check{i}'])}")
    print("-" * 120)
    fails_r = sum(1 for i in range(1, 6) if not raw[f"check{i}"]["passed"])
    fails_c = sum(1 for i in range(1, 6) if not clean[f"check{i}"]["passed"])
    print(f"raw: {5 - fails_r}/5 passed · cleaned: {5 - fails_c}/5 passed · "
          f"JSON: {out_path}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Phase-2 five data-quality checks on raw + cleaned data."
    )
    parser.add_argument("--raw", default="data/messy",
                        help="raw dataset directory (default: data/messy)")
    parser.add_argument("--clean", default="data/cleaned",
                        help="cleaned dataset directory (default: data/cleaned)")
    parser.add_argument("--out", default="data/quality_checks.json",
                        help="output JSON path (default: data/quality_checks.json)")
    args = parser.parse_args()

    raw_dir, clean_dir = Path(args.raw), Path(args.clean)
    out_path = Path(args.out)

    raw = run_checks(raw_dir)
    clean = run_checks(clean_dir)
    summary = build_summary(raw, clean)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"raw": raw, "cleaned": clean, "summary": summary},
                  f, indent=2, allow_nan=False)
        f.write("\n")

    print_report(raw, clean, out_path, raw_dir, clean_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
