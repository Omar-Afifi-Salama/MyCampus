# =====================================================================
# SECTION 8 - exams office + marker's desk: assessments and submissions.
# Assessments follow the frozen grade blueprint: 9 items per offering
# (quiz1 w2, assignment1 w3, quiz2 w5, assignment2 w6, midterm w6, quiz3 w8,
# assignment3 w9, assignment4 w11, final w12), each max_score = 100.
# Score formula, said aloud:
#   score = clip( ability*18 + (affinity + appraisal)*8 + item_jitter
#                 + module_difficulty - deadline_dip + N(0,7), 0, 100 ),
#   rounded.
# where ability is prior GPA, appraisal ~ U(-0.3,0.3) is a small per-hand-in
# "how it went" term, item_jitter ~ U(-3,3) is one difficulty draw per item
# (same for every student in the offering), module_difficulty is the module's
# PERMANENT difficulty_offset ~ U(-6,+6) (same for every item and every term
# the module runs — per-module difficulty ±6 marks, so the league table has
# real spread), and deadline_dip is 5 pts in week 6 and 4 pts in week 8.
# Submissions land 0..2 days after the due date (Friday of week_due), so
# nothing ever lands during the reading week.
# =====================================================================

import csv
import os
from datetime import timedelta

from gen.config import CURRENT_WEEK, FROZEN_HEADERS, GRADE_BLUEPRINT, GRADE_CURVE, \
    POST_READING_DIP, WEEK6_DIP, WEEKS
from gen.rng import clip, rf, rgauss, rint


def build_assessments(offerings):
    for off in offerings:
        for (atype, item_no, weight, week_due) in GRADE_BLUEPRINT:
            off["assessments"].append(
                {"assessment_id": "AS%04d" % 0, "offering": off,
                 "assessment_type": atype, "item_no": item_no,
                 "weight_pct": weight, "week_due": week_due, "max_score": 100,
                 "item_jitter": rf() * 6 - 3,   # per-item difficulty jitter U(-3,3)
                 "due": off["start"] + timedelta(days=(week_due - 1) * 7 + 4)})
    n = 0
    for off in offerings:
        for a in off["assessments"]:
            n += 1
            a["assessment_id"] = "AS%04d" % n


def write_assessments(clean_dir, offerings):
    path = os.path.join(clean_dir, "assessments.csv")
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["assessments"].split(","))
        for off in offerings:
            for a in off["assessments"]:
                w.writerow((a["assessment_id"], off["offering_id"],
                            a["assessment_type"], a["item_no"],
                            a["weight_pct"], a["week_due"], a["max_score"]))


def write_submissions(clean_dir, offerings, stats):
    """Submissions are streamed; scores are also parked on each enrollment so
    the outcomes section can synthesize final_result from the SAME numbers."""
    path = os.path.join(clean_dir, "submissions.csv")
    n_sub = 0
    score_sum = score_n = 0            # past (completed) terms only
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["submissions"].split(","))
        row = w.writerow
        for off in offerings:
            is_current = off["term"]["is_current"]
            if is_current:
                cutoff_week = min(WEEKS, CURRENT_WEEK)     # frozen at week 8
            else:
                cutoff_week = WEEKS
            for a in off["assessments"]:
                if a["week_due"] > cutoff_week:
                    continue           # that hand-in has not happened "yet"
                for enr in off["roster"]:
                    if enr["drop_week"] and a["week_due"] > enr["drop_week"]:
                        continue       # dropped before this deadline
                    s = enr["student"]
                    dip = WEEK6_DIP if a["week_due"] == 6 else \
                        (POST_READING_DIP if a["week_due"] == 8 else 0)
                    appraisal = rf() * 0.6 - 0.3
                    score = int(round(clip(
                        s["ability"] * 18 + (enr["affinity"] + appraisal) * 8
                        + a["item_jitter"]
                        + off["module"]["difficulty_offset"]   # per-module ±6
                        - dip + GRADE_CURVE + rgauss(0, 7), 0, 100)))
                    n_sub += 1
                    enr["scores"].append((a["weight_pct"], score))
                    if not is_current:
                        score_sum += score
                        score_n += 1
                    submitted = a["due"] + timedelta(days=rint(0, 2))
                    row(("SUB%06d" % n_sub, a["assessment_id"], s["student_id"],
                         submitted.isoformat(), score))
    stats["submissions_rows"] = n_sub
    stats["mean_score_past"] = score_sum / float(score_n)
