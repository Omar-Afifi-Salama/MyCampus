# =====================================================================
# SECTION 10 - health-app diary: wellbeing.
# Opt-in cohort: ~15% of students (300 full / 12 small), choosing the opt-in
# with a +30%-ish realistic self-selection bias: on-campus residents weigh
# more, commutes weigh less, engagement lifts the odds. The diary runs
# term-start -> term-end for every term (current term: -> the freeze date).
# Daily laws, said aloud:
#   sleep ~ N(7, 0.9), minus 0.8h on each of the 7 days BEFORE a BIG deadline
#   of one of that student's own courses (the big deadlines = each course's
#   midterm and final exam; small quizzes/assignments do not cost sleep);
#   stress = clip(round(3 - (sleep-7)), 1..5) (inverse of the sleep margin);
#   mood = clip(round(6 - stress), 1..5); active_minutes ~ N(35,15) clipped
#   to 0..90.
# Device is per-STUDENT (A for ~60%, fixed). PRISTINE: no device offset, no
# unit errors - those live in the messy data only.
# =====================================================================

import csv
import os
from datetime import timedelta

from gen.config import FREEZE_OFFSET, FROZEN_HEADERS, SLEEP_DIP, SLEEP_MU, \
    SLEEP_SD, TERM_LEN_DAYS
from gen.rng import clip, rf, rgauss, roll_weighted_sample


def pick_wellbeing_cohort(students, n_cohort):
    """Opt-in bias: residents x1.3, commuters penalised, high engagement lifts
    the odds - the paper's '30% realistic opt-in bias'."""
    items = [s for s in students]
    weights = []
    for s in items:
        w = 1.3 if s["campus_resident"] else 1.0
        w *= 1.0 - min(s["commute_minutes"], 60) / 150.0
        w *= 0.6 + s["engagement"]
        weights.append(w)
    return roll_weighted_sample(items, weights, n_cohort)


def write_wellbeing(clean_dir, enrollments, terms, cohort, stats):
    path = os.path.join(clean_dir, "wellbeing.csv")
    n_wb = 0
    sleep_dev_week = {}        # (device, week-index-in-term) -> [sum, count]
    sleep_by_student = {}      # student_id -> [sum, count]
    enroll_by_student = {}
    for enr in enrollments:    # due dates of each student's OWN courses
        enroll_by_student.setdefault(enr["student_id"], []).append(enr)
    devices = {}
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["wellbeing"].split(","))
        row = w.writerow
        for s in cohort:
            device = "A" if rf() < 0.60 else "B"     # fixed per student
            devices[s["student_id"]] = device
            # deadline dates of this student's own courses, per term window
            for term in terms:
                dip_days = set()
                for enr in enroll_by_student.get(s["student_id"], []):
                    if enr["term"] is not term:
                        continue
                    for a in enr["offering"]["assessments"]:
                        if a["assessment_type"] not in ("midterm", "final_exam"):
                            continue          # only BIG deadlines cost sleep
                        for back in range(1, 8):          # 7 days before
                            dip_days.add(a["due"] - timedelta(days=back))
                limit = FREEZE_OFFSET if term["is_current"] else TERM_LEN_DAYS - 1
                for k in range(limit + 1):
                    d = term["start"] + timedelta(days=k)
                    sleep = clip(SLEEP_MU - (SLEEP_DIP if d in dip_days else 0)
                                 + rgauss(0, SLEEP_SD), 2.5, 11.0)
                    sleep = round(sleep, 1)
                    stress = int(round(clip(3 - (sleep - SLEEP_MU)
                                            + rgauss(0, 0.35), 1, 5)))
                    mood = int(round(clip(6 - stress + rgauss(0, 0.40), 1, 5)))
                    active = int(round(clip(rgauss(35, 15), 0, 90)))
                    n_wb += 1
                    key = (device, term["term_id"], k // 7 + 1)
                    acc = sleep_dev_week.setdefault(key, [0.0, 0])
                    acc[0] += sleep
                    acc[1] += 1
                    acc2 = sleep_by_student.setdefault(s["student_id"], [0.0, 0])
                    acc2[0] += sleep
                    acc2[1] += 1
                    row((s["student_id"], d.isoformat(), "%.1f" % sleep,
                         stress, mood, active, device))
    stats["wellbeing_rows"] = n_wb
    stats["wellbeing_cohort"] = [s["student_id"] for s in cohort]
    stats["devices"] = devices
    stats["sleep_dev_week"] = sleep_dev_week
    stats["sleep_by_student"] = sleep_by_student
