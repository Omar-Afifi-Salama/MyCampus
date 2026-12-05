# =====================================================================
# SECTION 13 - invariants: fail LOUDLY if the world is broken.
# =====================================================================

import csv
import os
from datetime import timedelta

from gen.config import CURRENT_WEEK, FREEZE_OFFSET, FROZEN_HEADERS, \
    GRADE_BLUEPRINT, READING_WEEK

REQUIRED_FILES = ["students", "instructors", "modules", "terms",
                  "course_offerings", "enrollments", "lectures", "attendance",
                  "assessments", "submissions", "activity", "wellbeing"]


def check_invariants(clean_dir, offerings, enrollments, terms, stats, scale):
    current = terms[-1]
    # (a) headers byte-exact vs the frozen strings, and exactly the 12 files.
    files = sorted(f for f in os.listdir(clean_dir) if not f.endswith(".gz"))
    assert files == sorted(n + ".csv" for n in REQUIRED_FILES), files
    for name in REQUIRED_FILES:
        with open(os.path.join(clean_dir, name + ".csv")) as fh:
            first = fh.readline().rstrip("\n")
        assert first == FROZEN_HEADERS[name], name
    # (b) unique PKs on the modest tables (big streams use strict running
    # counters - uniqueness by construction).
    for name, key in (("students", 0), ("instructors", 0), ("modules", 0),
                      ("terms", 0), ("course_offerings", 0), ("enrollments", 0)):
        with open(os.path.join(clean_dir, name + ".csv")) as fh:
            rows = list(csv.reader(fh))[1:]
        ids = [r[0] for r in rows]
        assert len(set(ids)) == len(ids), "duplicate PK in " + name
    # (c) blueprint sums to 100
    assert sum(b[2] for b in GRADE_BLUEPRINT) == 100
    # (d) FK integrity, sampled on the big streams but exhaustive in memory:
    lec_map = {l["lecture_id"]: (l["offering_id"], l["week"])
               for off in offerings for l in off["lectures"]}
    as_map = {a["assessment_id"]: (a["offering"]["offering_id"], a)
              for off in offerings for a in off["assessments"]}
    rosters = {off["offering_id"]: {e["student_id"] for e in off["roster"]}
               for off in offerings}
    term_of = {off["offering_id"]: off["term"] for off in offerings}
    freeze = current["start"] + timedelta(days=FREEZE_OFFSET)

    def stream_check(name, test):
        with open(os.path.join(clean_dir, name + ".csv")) as fh:
            fh.readline()
            i = 0
            for line in fh:
                i += 1
                if i % 997 == 0:
                    test(line.rstrip("\n").split(","))
        return i

    n_att_files = stream_check("attendance", lambda f: (
        assert_true(f[1] in lec_map, "attendance FK"),
        assert_true(off_enrolled(f, lec_map, rosters), "attendance roster"),
        assert_true(f[3] in ("present", "late", "absent"), "status")))
    assert n_att_files == stats["attendance_rows"], "attendance row count"

    def sub_test(f):
        oid, a = as_map[f[1]]
        assert_true(f[2] in rosters[oid], "submission roster")
        assert_true(a["offering"]["offering_id"] == oid, "submission FK")
        if term_of[oid]["is_current"]:
            assert_true(f[3] <= freeze.isoformat(), "current-term date")

    stream_check("submissions", sub_test)

    def act_test(f):
        oid = f[1]
        assert_true(f[2] in rosters[oid], "activity FK")
        if term_of[oid]["is_current"]:
            assert_true(f[3] <= freeze.isoformat(), "current-term date")

    stream_check("activity", act_test)
    # (e) reading week: never any lecture row; attendance cannot reference one.
    assert all(l["week"] != READING_WEEK for off in offerings
               for l in off["lectures"]), "lectures in reading week"
    # (f) current term: lectures stop at week 8; every 2026A final_result empty
    # (unregistered_on carries the observed drop); big-stream dates cut at the
    # freeze date (checked above by sampling).
    assert all(l["week"] <= CURRENT_WEEK for off in offerings
               for l in off["lectures"] if off["term"]["is_current"])
    assert all(enr["final_result"] is None for enr in enrollments
               if enr["term"]["is_current"]), "current-term result leaked"
    withdrawn_current = [e for e in enrollments
                         if e["term"]["is_current"] and e["drop_week"]]
    assert all(e["unregistered_on"] for e in withdrawn_current)
    # (g) grade-label completeness: 9 scores per completed enrollment,
    # 6 for non-withdrawn current enrollments (items due up to week 8).
    for enr in enrollments:
        if enr["term"]["is_current"] or enr["drop_week"]:
            continue
        assert len(enr["scores"]) == 9, enr["enrollment_id"]
    assert all(len(e["scores"]) == 6 for e in enrollments
               if e["term"]["is_current"] and not e["drop_week"])
    # (h) sober means
    assert 0.80 <= stats["attendance_rate"] <= 0.90, stats["attendance_rate"]
    if stats["mean_score_past"] > 0:
        assert 65.0 <= stats["mean_score_past"] <= 82.0, \
            stats["mean_score_past"]
    # (i) enrollment volume at full scale
    if scale == "full":
        assert 38000 <= len(enrollments) <= 42000, len(enrollments)


def assert_true(cond, msg):
    if not cond:
        raise AssertionError(msg)


def off_enrolled(f, lec_map, rosters):
    oid, _week = lec_map[f[1]]
    return f[2] in rosters[oid]
