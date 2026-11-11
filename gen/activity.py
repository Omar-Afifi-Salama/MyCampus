# =====================================================================
# SECTION 9 - VLE log: daily clicks per (student x offering x day).
# One row per day of the term (weeks 1..12, or 1..8 in the current term),
# days AFTER a withdrawal are gone (the student left). Click count formula,
# said aloud: clicks ~ Poisson( engagement * weekly_rhythm(day) * affinity
# * 30 ), with rhythm low at weekends and 0.35x low-trough in the reading
# week (both stated behaviour laws). NO other tricks live here: the messy
# script owns bot bursts and duplicates. The CLEAN world stays pristine.
# =====================================================================

import csv
import os
from datetime import timedelta

from gen.config import CLICK_BASE, FREEZE_OFFSET, FROZEN_HEADERS, \
    READING_FACTOR, READING_WEEK, RHYTHM, TERM_LEN_DAYS
from gen.rng import rpoisson


def write_activity(clean_dir, offerings, stats):
    path = os.path.join(clean_dir, "activity.csv")
    n_act = click_sum = 0
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(FROZEN_HEADERS["activity"].split(","))
        row = w.writerow
        for off in offerings:
            term = off["term"]
            limit = FREEZE_OFFSET if term["is_current"] else TERM_LEN_DAYS - 1
            # precompute the 84 (or 56) day strings once per offering-term
            dates = [(term["start"] + timedelta(days=k)).isoformat()
                     for k in range(limit + 1)]
            for enr in off["roster"]:
                lam0 = enr["student"]["engagement"] * enr["affinity"] * CLICK_BASE
                max_off = limit
                if enr["drop_week"]:
                    stop = (term["start"]
                            + timedelta(days=(enr["drop_week"] - 1) * 7 + 4))
                    max_off = min(max_off, (stop - term["start"]).days)
                    # nothing after the drop week
                for k in range(max_off + 1):
                    lam = lam0 * RHYTHM[k % 7]
                    if k // 7 == READING_WEEK - 1:
                        lam *= READING_FACTOR
                    clicks = rpoisson(lam)
                    n_act += 1
                    click_sum += clicks
                    row(("ACT%07d" % n_act, off["offering_id"],
                         enr["student_id"], dates[k], clicks))
    stats["activity_rows"] = n_act
    stats["mean_clicks"] = click_sum / float(n_act)
