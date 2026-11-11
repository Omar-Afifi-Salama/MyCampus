# =====================================================================
# SECTION 7 - timetable + lecture-hall door: lectures and attendance.
# 22 scheduled sessions per offering (2 per week x 11 teaching weeks;
# week 7 is the reading week and gets ZERO rows - an honest calendar gap).
# Current term: only weeks 1..8 exist, because that is all of history that
# has happened "today". Attendance: one row per enrolled student x session,
# status from commitment and commute: absent prob = 0.18 - 0.14*commitment
# + commute/600 (clipped), late prob = 0.09 - 0.05*commitment + commute/900.
# =====================================================================

import csv
import os
from datetime import timedelta

from gen.config import CURRENT_WEEK, FROZEN_HEADERS, READING_WEEK, WEEKS
from gen.rng import rf


def build_lectures(offerings):
    """Two sessions per teaching week: Monday lecture, Thursday lab
    (alternating lecture/lab by session index). Reading week: skipped."""
    for off in offerings:
        cutoff = CURRENT_WEEK if off["term"]["is_current"] else WEEKS
        n = 0
        for w in range(1, cutoff + 1):
            if w == READING_WEEK:
                continue                     # reading week: no sessions at all
            for delta in (0, 3):
                n += 1
                off["lectures"].append(
                    {"lecture_id": "", "offering_id": off["offering_id"],
                     "week": w, "session_type": ["lecture", "lab"][n % 2],
                     "date": off["start"] + timedelta(days=(w - 1) * 7 + delta)})
    n = 0
    for off in offerings:
        for lec in off["lectures"]:
            n += 1
            lec["lecture_id"] = "L%05d" % n


def write_lectures_and_attendance(clean_dir, offerings, stats):
    """Writes lectures.csv, then attendance.csv streamed row by row (the full
    scale is ~880k rows, so we never hold them all in memory)."""
    lpath = os.path.join(clean_dir, "lectures.csv")
    with open(lpath, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["lectures"].split(","))
        for off in offerings:
            for lec in off["lectures"]:
                w.writerow((lec["lecture_id"], off["offering_id"], lec["week"],
                            lec["date"].isoformat(), lec["session_type"]))
    apath = os.path.join(clean_dir, "attendance.csv")
    n_att = n_pres = n_late = n_abs = 0
    with open(apath, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["attendance"].split(","))
        row = w.writerow
        for off in offerings:
            for lec in off["lectures"]:
                lw = lec["week"]
                for enr in off["roster"]:
                    if enr["drop_week"] and lw > enr["drop_week"]:
                        continue              # dropped: nothing after drop week
                    u = rf()                  # one roll: absent / late / present
                    if u < enr["absent_p"]:
                        n_abs += 1
                    elif u < enr["absent_p"] + enr["late_p"]:
                        n_late += 1
                    else:
                        n_pres += 1
                    n_att += 1
                    row(("A%07d" % n_att, lec["lecture_id"], enr["student_id"],
                         "absent" if u < enr["absent_p"] else
                         ("late" if u < enr["absent_p"] + enr["late_p"] else "present")))
    stats["attendance_rows"], stats["attendance_rate"] = \
        n_att, (n_pres + n_late) / float(n_att)
    stats["n_present"], stats["n_late"], stats["n_absent"] = n_pres, n_late, n_abs
