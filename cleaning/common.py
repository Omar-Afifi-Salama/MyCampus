# -*- coding: utf-8 -*-
"""cleaning.common — constants, SQL/formatting helpers, and the pipeline Ctx.

Split out of the original single-file clean_data.py verbatim (no behavior
change): the frozen header/type/PK/FK contracts, the NULLSTR sentinel, the
garbage-token vocabulary, the SQL literal/cast helpers and the deterministic
formatting helpers, plus the Ctx pipeline-state object every stage mutates.
"""

from __future__ import annotations

import statistics  # imported by the original single-file pipeline (kept)

import duckdb

# ---------------------------------------------------------------- constants
# NULLSTR is a sentinel read_csv uses INSTEAD of treating the empty cell as
# NULL. Why: SCHEMA.md says "empty cell = NULL", but the mess plan ALSO plants
# garbage tokens. If empty cells arrived already-NULL we could no longer COUNT
# them in S2 or tell them apart from "never existed". With the sentinel the ''
# survives into the raw view so S2 can NULL it and count it honestly.
NULLSTR = "~~NULL~~"

# Garbage-cell vocabulary per SCHEMA.md mess-plan block 3, matched
# case-insensitively after whitespace strip. The empty cell is handled as
# its own token (see NULLSTR above).
GARBAGE_TOKENS = ("n/a", "-", "null", NULLSTR)

TABLES = [
    "students", "instructors", "modules", "terms", "course_offerings",
    "enrollments", "lectures", "attendance", "assessments", "submissions",
    "activity", "wellbeing",
]

# FROZEN exact headers (SCHEMA.md — column order is the contract, asserted
# at read AND write time).
HEADERS = {
    "students": ["student_id", "first_name", "last_name", "gender",
                 "cohort_year", "program", "imd_band", "region",
                 "campus_resident", "commute_minutes", "prior_gpa"],
    "instructors": ["instructor_id", "first_name", "last_name", "department"],
    "modules": ["module_code", "title", "credit_points", "department"],
    "terms": ["term_id", "term_name", "start_date", "end_date", "is_current"],
    "course_offerings": ["offering_id", "module_code", "term_id", "instructor_id"],
    "enrollments": ["enrollment_id", "student_id", "offering_id",
                    "registered_on", "unregistered_on", "final_result"],
    "lectures": ["lecture_id", "offering_id", "week", "date", "session_type"],
    "attendance": ["attendance_id", "lecture_id", "student_id", "status"],
    "assessments": ["assessment_id", "offering_id", "assessment_type",
                    "item_no", "weight_pct", "week_due", "max_score"],
    "submissions": ["submission_id", "assessment_id", "student_id",
                    "submitted_on", "score"],
    "activity": ["activity_id", "offering_id", "student_id", "date", "clicks"],
    "wellbeing": ["student_id", "date", "sleep_hours", "stress_level", "mood",
                  "active_minutes", "device"],
}

# Column types from SCHEMA.md. Every *_id (and module_code / term_id) is a
# STRING CODE in this project ('S0001', 'SUB255459', 'ACT0334942', '2024A') —
# they are zero-padded so lexicographic order = numeric order (used by the
# "keep lowest id" rules). Unlisted columns stay trimmed VARCHAR. Only real
# numerics/dates/booleans are typed. 'week' could in theory be a string but
# SCHEMA says "week 7 = reading week" — integer.
TYPES = {
    "students": {"cohort_year": "int", "imd_band": "int",
                 "campus_resident": "bool", "commute_minutes": "int",
                 "prior_gpa": "float"},
    "instructors": {},
    "modules": {"credit_points": "int"},
    "terms": {"start_date": "date", "end_date": "date", "is_current": "bool"},
    "course_offerings": {},
    "enrollments": {"registered_on": "date", "unregistered_on": "date"},
    "lectures": {"week": "int", "date": "date"},
    "attendance": {},
    "assessments": {"item_no": "int", "weight_pct": "int", "week_due": "int",
                    "max_score": "int"},
    "submissions": {"submitted_on": "date", "score": "float"},
    "activity": {"date": "date", "clicks": "int"},
    "wellbeing": {"date": "date", "sleep_hours": "float", "stress_level": "int",
                  "mood": "int", "active_minutes": "int"},
}

# Primary keys used for the "no fake PK collisions" invariant.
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

# Deterministic output ordering (PK order makes re-runs byte-identical).
ORDER_BY = {t: ", ".join('"%s"' % c for c in PKS[t]) for t in TABLES}

# Foreign keys for the "every output row's FKs are valid" invariant
# (table → list of (fk_col, parent_table, parent_col); [] = no FKs).
FOREIGN_KEYS = [
    ("students", []),
    ("instructors", []),
    ("modules", []),
    ("terms", []),
    ("course_offerings",
     [("module_code", "modules", "module_code"),
      ("term_id", "terms", "term_id"),
      ("instructor_id", "instructors", "instructor_id")]),
    ("enrollments",
     [("student_id", "students", "student_id"),
      ("offering_id", "course_offerings", "offering_id")]),
    ("lectures",
     [("offering_id", "course_offerings", "offering_id")]),
    ("attendance",
     [("lecture_id", "lectures", "lecture_id"),
      ("student_id", "students", "student_id")]),
    ("assessments",
     [("offering_id", "course_offerings", "offering_id")]),
    ("submissions",
     [("assessment_id", "assessments", "assessment_id"),
      ("student_id", "students", "student_id")]),
    ("activity",
     [("offering_id", "course_offerings", "offering_id"),
      ("student_id", "students", "student_id")]),
    ("wellbeing", [("student_id", "students", "student_id")]),
]

# Mess-plan blocks (SCHEMA.md). Block 5 orders: unique (activity exact,
# submissions conflicting); block 6 = device offset; block 7 = units.
STAGE_NAMES = {
    "S0": "load", "S1": "label chaos (block 1)", "S2": "garbage cells (block 3)",
    "S3": "EU dates (block 4)", "S4": "range/validity (block 2+9 point)",
    "S4b": "weights repair (block 11)", "S4c": "backdated submissions (block 12)",
    "S5": "duplicates (block 5)", "S6": "orphan FKs (block 10)",
    "S7": "unit chaos (block 7)", "S8": "systematic error (block 6)",
    "S9": "missing data MCAR/MAR/MNAR (block 8)",
    "S10": "outliers point/collective/contextual (block 9)",
}

VIEW_PREFIX = "__repo"


# ------------------------------------------------------------------ helpers
def sqlq(s: str) -> str:
    """SQL string literal (single-quote escaped)."""
    return "'" + str(s).replace("'", "''") + "'"


sqlq_col = (lambda c: '"' + c.replace('"', '""') + '"')


def is_garbage_sql(col: str) -> str:
    """SQL predicate: raw string is an empty/garbage cell (tokens, case-insens.)."""
    toks = ",".join(sqlq(t) for t in GARBAGE_TOKENS)
    return (f'({col} IS NULL OR trim({col}) = \'\' '
            f'OR lower(trim({col})) IN ({toks}))')


def garb_str_expr(col: str) -> str:
    """NULL the garbage cell; otherwise keep the trimmed string."""
    return (f'CASE WHEN {is_garbage_sql(col)} THEN NULL '
            f'ELSE trim({col}) END')


def garb_typed_expr(col: str, typ: str) -> str:
    """Garbage-nulled then TRY_CAST per SCHEMA type (dates stay VARCHAR for S3)."""
    base = garb_str_expr(col)
    if typ == "int":
        return f'TRY_CAST({base} AS BIGINT)'
    if typ == "float":
        return f'TRY_CAST({base} AS DOUBLE)'
    if typ == "bool":
        return (f'CASE WHEN lower({base}) IN (\'true\',\'t\',\'1\',\'yes\',\'y\') '
                f'THEN TRUE WHEN lower({base}) IN (\'false\',\'f\',\'0\',\'no\',\'n\') '
                f'THEN FALSE ELSE NULL END')
    if typ == "date":
        # dates are repaired + cast in S3; here only garbage-nulled
        return base
    return base


def eu_date_expr(col: str) -> str:
    """ISO-first; DD/MM/YYYY fallback (strptime). Unknown garbage stays NULL."""
    pat = r'^[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}$'
    return (f'CASE WHEN TRY_CAST({col} AS DATE) IS NOT NULL '
            f'THEN TRY_CAST({col} AS DATE) '
            f'WHEN {col} IS NOT NULL AND regexp_matches(trim({col}), {sqlq(pat)}) '
            f'THEN CAST(strptime(trim({col}), \'%d/%m/%Y\') AS DATE) '
            f'ELSE NULL END')


def eu_count_sql(col: str) -> str:
    """Count EU-pattern cells (and the day>12 evidence subset) in one query."""
    pat = r'^([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})$'
    return (f'SELECT '
            f'count(*) FILTER (WHERE {col} IS NOT NULL AND '
            f'regexp_matches(trim({col}), {sqlq(pat)})) AS eu_all, '
            f'count(*) FILTER (WHERE {col} IS NOT NULL AND '
            f'TRY_CAST(regexp_extract(trim({col}), {sqlq(pat)}, 1) AS BIGINT) > 12 AND '
            f'regexp_matches(trim({col}), {sqlq(pat)})) AS eu_evidence '
            f'FROM {{view}}')


def fmt_float(v) -> str:
    """Shortest deterministic float print (python repr = round-trip exact)."""
    return repr(float(v))


def fmt_cell(v, typ: str) -> str:
    """Value → CSV cell per SCHEMA conventions (NULL='', bool 'true'/'false')."""
    if v is None:
        return ""
    if typ == "bool":
        return "true" if bool(v) else "false"
    if typ == "float":
        return fmt_float(v)
    if typ == "date":
        return v.isoformat() if hasattr(v, "isoformat") else str(v)
    return str(v)


def median(seq):
    """Deterministic median (sorted middle, never touches randomness)."""
    s = sorted(x for x in seq if x is not None)
    n = len(s)
    if n == 0:
        return None
    m = n // 2
    return s[m] if n % 2 else (s[m - 1] + s[m]) / 2.0


# --------------------------------------------------------------------- Ctx
class Ctx:
    """Pipeline state: db connection, current view per table, report data."""

    def __init__(self, args):
        self.args = args
        self.conn = duckdb.connect(":memory:")
        self.views = {}            # table -> current DuckDB view name
        self.missing = set()       # tables whose CSV was absent in --in
        self.actions = []          # [{"stage","what","n","why"}...] for report
        self.count_in = {}
        self.count_out = {}
        self.offset_est = None     # S8 estimated device-A offset, hours
        self.offset_applied = False
        self.contextual_flagged = []  # S10 reading-week suspect offerings
        self.s1_map = {}
        self.pk_extra_deduped = 0
        self.report_note = []

    def log(self, stage: str, what: str, n, why: str = ""):
        row = {"stage": stage, "stage_name": STAGE_NAMES.get(stage, stage),
               "what": what, "n": n if n is not None else 0}
        if why:
            row["why"] = why
        self.actions.append(row)
        print(f"  [{stage}] {what}: n={row['n']}" + (f" — {why}" if why else ""))

    def q1(self, sql, default=None):
        row = self.conn.execute(sql).fetchone()
        return row[0] if row and row[0] is not None else default

    def view(self, table):  # current view name shortcut
        return self.views[table]
