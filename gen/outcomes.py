# =====================================================================
# SECTION 11 - outcome synthesis (registrar office).
# Grade = weighted mark over the 9 graded items: mark = sum(score*weight)
# (weights sum to 100, so the weighted mark is already 0-100). Thresholds
# from SCHEMA.md: <40 Fail, >=40 Pass, >=70 Distinction.
# PAST terms: every non-withdrawn enrollment gets a final_result label;
# withdrawn ones get 'Withdrawn'. CURRENT term: results are NOT official
# yet, so final_result stays NULL (empty cell) for everyone - but a drop is
# observable now, so Withdrawn students get unregistered_on and an empty
# result instead.
# =====================================================================

import csv
import os
from datetime import timedelta

from gen.config import FROZEN_HEADERS, GRADE_DISTINCTION, GRADE_PASS


def synthesize_outcomes(enrollments, stats):
    grade_counts = {"Fail": 0, "Pass": 0, "Distinction": 0, "Withdrawn": 0}
    mean_by_term = {}
    for enr in enrollments:
        term = enr["term"]
        if enr["drop_week"]:
            stop = term["start"] + timedelta(days=(enr["drop_week"] - 1) * 7 + 4)
            enr["unregistered_on"] = stop.isoformat()
        if term["is_current"]:
            continue                      # results not official "yet"
        if enr["drop_week"]:
            enr["final_result"] = "Withdrawn"
            grade_counts["Withdrawn"] += 1
            continue
        weighted = sum(score * wgt for wgt, score in enr["scores"]) / 100.0
        result = ("Fail" if weighted < GRADE_PASS else
                  "Distinction" if weighted >= GRADE_DISTINCTION else "Pass")
        enr["final_result"] = result
        grade_counts[result] += 1
        acc = mean_by_term.setdefault(term["term_id"], [0.0, 0])
        acc[0] += weighted
        acc[1] += 1
    stats["grade_counts"] = grade_counts
    stats["mean_weighted_by_term"] = {
        k: round(v[0] / v[1], 3) for k, v in mean_by_term.items()}


def write_enrollments(clean_dir, enrollments):
    path = os.path.join(clean_dir, "enrollments.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["enrollments"].split(","))
        for enr in enrollments:
            w.writerow((enr["enrollment_id"], enr["student_id"],
                        enr["offering_id"], enr["registered_on"],
                        enr["unregistered_on"] or "", enr["final_result"] or ""))
