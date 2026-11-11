"""Shared mutable state, frozen constants and primitive helpers.

ONE `random.Random("MyCampus-messy")` instance (rng) drives every block, in
the exact call order run_pipeline (messy/cli.py) plants them. The mutable globals
below are rebound by reset_state() so --selftest can run the pipeline
twice; block code must therefore reach them as attributes of this module
(state.state, state.pristine, state.touched, ...) rather than importing
them by name.
"""

from __future__ import annotations

import csv
import hashlib
import os
import random
from datetime import date

# --------------------------------------------------------------------------
# CONSTANTS
# --------------------------------------------------------------------------

SEED = "MyCampus-messy"        # frozen seed -- same mess every run (a str seed
                               # is hashed by random.Random via SHA-512, v2;
                               # derived from the generator's "MyCampus" so the
                               # whole pipeline tells one reproducibility story)
GENERATED_AT = "2026-11-05"    # pinned, never "now", so runs reproduce

FROZEN_HEADERS = {
    "students": (
        "student_id,first_name,last_name,gender,cohort_year,program,imd_band,"
        "region,campus_resident,commute_minutes,prior_gpa"
    ),
    "instructors": "instructor_id,first_name,last_name,department",
    "modules": "module_code,title,credit_points,department",
    "terms": "term_id,term_name,start_date,end_date,is_current",
    "course_offerings": "offering_id,module_code,term_id,instructor_id",
    "enrollments": (
        "enrollment_id,student_id,offering_id,registered_on,unregistered_on,"
        "final_result"
    ),
    "lectures": "lecture_id,offering_id,week,date,session_type",
    "attendance": "attendance_id,lecture_id,student_id,status",
    "assessments": (
        "assessment_id,offering_id,assessment_type,item_no,weight_pct,"
        "week_due,max_score"
    ),
    "submissions": "submission_id,assessment_id,student_id,submitted_on,score",
    "activity": "activity_id,offering_id,student_id,date,clicks",
    "wellbeing": "student_id,date,sleep_hours,stress_level,mood,active_minutes,device",
}

TABLES = list(FROZEN_HEADERS)

PRIMARY_KEY = {
    "students": "student_id",
    "instructors": "instructor_id",
    "modules": "module_code",
    "terms": "term_id",
    "course_offerings": "offering_id",
    "enrollments": "enrollment_id",
    "lectures": "lecture_id",
    "attendance": "attendance_id",
    "assessments": "assessment_id",
    "submissions": "submission_id",
    "activity": "activity_id",
    "wellbeing": ("student_id", "date"),   # diary grain: student x day
}

BLOCK_NAMES = {
    1: "label chaos",
    2: "impossible values",
    3: "garbage cells",
    4: "EU-format dates",
    5: "duplicates",
    6: "systematic error",
    7: "unit chaos",
    8: "missing cells",
    9: "outliers",
    10: "orphan FKs",
    11: "weight sums break",
    12: "backdated submissions",
}

# Small tables we snapshot BEFORE planting, so log entries can show the truly
# pristine value even when a later block modifies a cell an earlier block
# already touched (e.g. an offset sleep cell later blanked by MCAR).
PRISTINE_KEEP = {"students", "modules", "wellbeing"}

# ---------------------------------------------------------------------------
# Shared mutable state (reset by run_pipeline, so --selftest can run twice)
# ---------------------------------------------------------------------------

state: dict = {}        # table -> {"header", "rows", "col", "n_orig"}
pristine: dict = {}     # table -> row copies taken BEFORE any planting
touched: set = set()    # tables actually modified (only they get rewritten)
problems: list = []     # the log entries
by_block: dict = {}     # block number -> entry count
by_track: dict = {}     # "block-subtype-table" -> count
used_activity: set = set()   # activity row indices already claimed (9b/9c)
rng = random.Random(SEED)
active_scale = "small"


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def as_num(value):
    """Parse a cell to float; None if it is blank, garbage, or text."""
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def as_int(value):
    number = as_num(value)
    if number is None:
        return None
    return int(round(number))


def pct_count(n_rows, fraction, minimum=1):
    """Rows to touch: 'percent of rows, but at least 1 if there are any'.

    This is why the tiny fixture still fires every block that has any data,
    while the full run scales up to the agreed full-size counts.
    """
    if n_rows <= 0:
        return 0
    return max(minimum, int(round(n_rows * fraction)))


def abs_count(spec_total, n_candidates, minimum=1):
    """For blocks with an agreed ABSOLUTE full-scale count (e.g. 6 students):
    clamp the spec into [minimum, available]."""
    if n_candidates <= 0:
        return 0
    return max(minimum, min(spec_total, n_candidates))


def sample_rows(n_rows, k):
    k = max(0, min(k, n_rows))
    return rng.sample(range(n_rows), k)


def column_index(table, column):
    return state[table]["col"][column]


def row_key(table, row):
    """A stable identifier the cleaner can use to find this row again."""
    pk = PRIMARY_KEY[table]
    col = state[table]["col"]
    if isinstance(pk, tuple):
        return "|".join(str(row[col[c]]) for c in pk)
    return str(row[col[pk]])


def original_value(table, row_index, column):
    """Pristine value of a cell BEFORE any planting.

    For PRISTINE_KEEP tables this is a real snapshot. For the huge tables
    (activity, attendance, and submissions rows) we keep no snapshot; instead
    the blocks are ORDERED so that each touched cell there is touched exactly
    once (or the value was untouched by anything earlier), so the value seen
    at first touch IS the pristine value. Garbage (block 3) is the only thing
    that could pre-touch those cells, and outliers (9) explicitly refuse to
    pick cells whose current value is not a clean number.
    """
    ci = column_index(table, column)
    if table in pristine:
        return pristine[table][row_index][ci]
    return state[table]["rows"][row_index][ci]


def add_entry(block, subtype, table, key, column, original, planted, note=""):
    """Append one log entry. EVERY planted change goes through here except
    the block-6 device-A offset, which by design is ONE group entry."""
    name = BLOCK_NAMES[block]
    problems.append(
        {
            "block": block,
            "name": name,
            "table": table,
            "key": key,
            "column": column,
            "original": original,
            "planted": planted,
            "_note": (subtype + (": " + note if note else "")),
        }
    )
    by_block[block] = by_block.get(block, 0) + 1
    track = f"{block}-{subtype}-{table}"
    by_track[track] = by_track.get(track, 0) + 1


def plant(table, row_index, column, planted_value, block, subtype, note=""):
    """The single door through which every cell change happens.

    It captures the pristine value, writes the change, and logs it. Because
    everything goes through this door, the invariant 'every planted change
    has a log entry' holds by construction."""
    rows = state[table]["rows"]
    key = row_key(table, rows[row_index])
    original = original_value(table, row_index, column)
    rows[row_index][column_index(table, column)] = planted_value
    touched.add(table)
    add_entry(
        block, subtype, table, key, column,
        original if str(original) != "" else None,
        planted_value if str(planted_value) != "" else None,
        note,
    )
    return original


def build_week_lookup():
    """Map each date -> (term_id, week) using the terms table.

    The terms calendar is the truth we use for anything week-based
    (reading week detection, per-week mean logging). Returns
    {date_str: (term_id, week_number)}."""
    mapping = {}
    terms = state.get("terms")
    if not terms:
        return mapping
    for row in terms["rows"][: terms["n_orig"]]:
        try:
            start = date.fromisoformat(row[column_index("terms", "start_date")])
            end = date.fromisoformat(row[column_index("terms", "end_date")])
        except (ValueError, TypeError):
            continue
        term_id = row[column_index("terms", "term_id")]
        day = start
        week = 1
        while day <= end and week <= 60:   # hard stop, defensive only
            mapping[day.isoformat()] = (term_id, week)
            day = date.fromordinal(day.toordinal() + 1)
            if (day - start).days % 7 == 0:
                week += 1
    return mapping


# --------------------------------------------------------------------------
# I/O: copy, load, write
# --------------------------------------------------------------------------

def read_table(path):
    if not os.path.exists(path):
        return None
    with open(path, newline="", encoding="utf-8") as handle:
        parsed = list(csv.reader(handle))
    if not parsed:
        return None
    header = parsed[0]
    body = parsed[1:]
    return {
        "header": header,
        "rows": body,
        "col": {name: k for k, name in enumerate(header)},
        "n_orig": len(body),
    }


def fingerprint_csv_files(directory):
    """md5 + size of every clean CSV -> dict; used to prove clean is untouched."""
    snapshot = {}
    if not os.path.isdir(directory):
        return snapshot
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".csv"):
            continue
        path = os.path.join(directory, name)
        with open(path, "rb") as handle:
            digest = hashlib.md5(handle.read()).hexdigest()
        stat = os.stat(path)
        snapshot[path] = {"md5": digest, "size": stat.st_size, "mtime_ns": stat.st_mtime_ns}
    return snapshot


def count_csv_rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return sum(1 for _ in csv.reader(handle)) - 1   # minus header


def write_table(table, directory):
    path = os.path.join(directory, table + ".csv")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(state[table]["header"])
        writer.writerows(state[table]["rows"])


def reset_state():
    global state, pristine, touched, problems, by_block, by_track, used_activity, active_scale
    state, pristine, touched, problems = {}, {}, set(), []
    by_block, by_track, used_activity = {}, {}, set()
    rng.seed(SEED)
