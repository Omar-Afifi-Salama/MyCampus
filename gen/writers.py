# =====================================================================
# SECTION 12 - writers: the small registry tables, then context.json
# ("what day is it / where are we in the term") and ground_truth.json
# (the pristine world, kept SMALL: constructs, expected outcomes, and sleep
# aggregates - never the 3.4M activity rows). Then a printed summary.
# =====================================================================

import csv
import json
import os
from datetime import timedelta

from gen.config import CURRENT_WEEK, FREEZE_OFFSET, FROZEN_HEADERS, \
    GRADE_BLUEPRINT, READING_WEEK, SEED, WEEKS


def format_bool(b):
    return "true" if b else "false"


def write_small_tables(clean_dir, students, instructors, modules, terms, offerings):
    with open(os.path.join(clean_dir, "students.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["students"].split(","))
        for s in students:
            w.writerow((s["student_id"], s["first_name"], s["last_name"],
                        s["gender"], s["cohort_year"], s["program"],
                        s["imd_band"], s["region"],
                        format_bool(s["campus_resident"]),
                        s["commute_minutes"], s["prior_gpa"]))
    with open(os.path.join(clean_dir, "instructors.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["instructors"].split(","))
        for i in instructors:
            w.writerow((i["instructor_id"], i["first_name"], i["last_name"],
                        i["department"]))
    with open(os.path.join(clean_dir, "modules.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["modules"].split(","))
        for m in modules:
            w.writerow((m["module_code"], m["title"], m["credit_points"],
                        m["department"]))
    with open(os.path.join(clean_dir, "terms.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["terms"].split(","))
        for t in terms:
            w.writerow((t["term_id"], t["term_name"], t["start"].isoformat(),
                        t["end"].isoformat(), format_bool(t["is_current"])))
    with open(os.path.join(clean_dir, "course_offerings.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["course_offerings"].split(","))
        for off in offerings:
            w.writerow((off["offering_id"], off["module_code"],
                        off["term"]["term_id"], off["instructor_id"]))


def build_context(terms):
    current = terms[-1]
    today = current["start"] + timedelta(days=FREEZE_OFFSET)
    blueprint = {}
    for atype, item_no, weight, week in GRADE_BLUEPRINT:
        b = blueprint.setdefault(atype, {"n_items": 0, "weight_each": weight,
                                         "weeks": []})
        b["n_items"] += 1
        b["weeks"].append(week)
    return {"today": today.isoformat(), "current_term": current["term_id"],
            "current_week": CURRENT_WEEK,
            "terms": [{"term_id": t["term_id"], "term_name": t["term_name"],
                       "start_date": t["start"].isoformat(),
                       "end_date": t["end"].isoformat(),
                       "is_current": t["is_current"]} for t in terms],
            "grades_blueprint": blueprint}, today


def build_ground_truth(students, enrollments, stats, terms, cohort, today):
    """The pristine world, small: per-student constructs, per-enrollment
    expected outcome, sleep aggregates, and the counters the next stage needs."""
    gt = {"meta": {"seed": SEED, "scale": stats["scale"],
                   "n_students": len(students), "n_offerings": stats["n_offerings"],
                   "today": today.isoformat(),
                   "current_term": terms[-1]["term_id"],
                   "current_week": CURRENT_WEEK},
          "students": {s["student_id"]: {
              "diligence": s["diligence"], "ability": s["ability"],
              "engagement": s["engagement"], "commitment": s["commitment"],
              "gender": s["gender"], "imd_band": s["imd_band"],
              "region": s["region"], "program": s["program"],
              "campus_resident": s["campus_resident"],
              "commute_minutes": s["commute_minutes"],
              "prior_gpa": s["prior_gpa"]} for s in students},
          "enrollments": {}, "wellbeing": {}, "true_patterns": {}}
    for enr in enrollments:
        gt["enrollments"][enr["enrollment_id"]] = {
            "student_id": enr["student_id"], "offering_id": enr["offering_id"],
            "expected_weighted": None if (enr["term"]["is_current"] or enr["drop_week"])
            else round(sum(s * w for w, s in enr["scores"]) / 100.0, 3),
            "expected_result": enr["final_result"] or None,
            "drop_week": enr["drop_week"] or None}
    gt["wellbeing"] = {"cohort": stats["wellbeing_cohort"],
                       "device": stats["devices"],
                       "true_sleep_mean_by_student": {
                           sid: round(v[0] / v[1], 4)
                           for sid, v in stats["sleep_by_student"].items()},
                       "sleep_mean_by_device_week": {
                           dev: {("%s_w%02d" % (tid, wk)): round(su / cn, 4)
                                 for (dv, tid, wk), (su, cn) in sorted(
                                     stats["sleep_dev_week"].items()) if dv == dev}
                           for dev in ("A", "B")}}
    gt["true_patterns"] = {
        "grade_counts": stats["grade_counts"],
        "mean_weighted_by_term": stats["mean_weighted_by_term"],
        "attendance_rate": round(stats["attendance_rate"], 4),
        "attendance_rows": stats["attendance_rows"],
        "submissions_rows": stats["submissions_rows"],
        "activity_rows": stats["activity_rows"],
        "wellbeing_rows": stats["wellbeing_rows"],
        "mean_score_past": round(stats["mean_score_past"], 4),
        "mean_clicks_per_row": round(stats["mean_clicks"], 4),
        "reading_week": READING_WEEK,
        "weeks_per_term": WEEKS}
    return gt
