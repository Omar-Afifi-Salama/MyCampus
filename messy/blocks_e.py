"""Blocks 9-10: outliers (point / collective / contextual) and orphan FKs."""

from __future__ import annotations

from . import state
from .state import (
    abs_count,
    as_int,
    as_num,
    build_week_lookup,
    column_index,
    pct_count,
    plant,
    sample_rows,
)

# --------------------------------------------------------------------------
# BLOCK 9 -- OUTLIERS (point / collective / contextual)
# --------------------------------------------------------------------------
# 9a point: a few scores set to 0 (real extreme) and a few to 999 (flat-out
#     impossible -- the column max is 100).
# 9b collective: 6 high-engagement students each get a 2-3-day burst of
#     20000-40000 clicks in THEIR heaviest exam week -- a bot-shaped pattern
#     hidden in the noise of a busy person.
# 9c contextual: one mid-sized offering's reading-week (week 7) activity is
#     inflated ~8x with normal-looking values. Each value is plausible; the
#     DAY is what is wrong. You can only see it against the calendar.
# --------------------------------------------------------------------------

def block9_outliers():
    subs = state.state.get("submissions")
    # 9a -- point outliers on scores (still-present scores only)
    if subs and subs["n_orig"]:
        sci = column_index("submissions", "score")
        candidates = [
            i for i in range(subs["n_orig"]) if as_num(subs["rows"][i][sci]) is not None
        ]
        n_zero = pct_count(subs["n_orig"], 30 / 360000.0)   # ~30 of ~360k
        n_999 = pct_count(subs["n_orig"], 25 / 360000.0)    # ~25 of ~360k
        picks = [candidates[j] for j in sample_rows(len(candidates), n_zero + n_999)]
        for i in picks[:n_zero]:
            plant("submissions", i, "score", "0", 9, "point-outlier-zero",
                  note="score 0 -- extreme but writable")
        for i in picks[n_zero:]:
            plant("submissions", i, "score", "999", 9, "point-outlier-999",
                  note="score 999 -- impossible, max_score is 100")

    acts = state.state.get("activity")
    if not acts or acts["n_orig"] == 0:
        return
    weeks = build_week_lookup()
    rows = acts["rows"]
    span = acts["n_orig"]
    stu_i = column_index("activity", "student_id")
    off_i = column_index("activity", "offering_id")
    dat_i = column_index("activity", "date")
    clk_i = column_index("activity", "clicks")

    # -- 9b -- collective bot bursts ----------------------------------------
    # total clicks per student (pristine span, clean numbers only)
    totals = {}
    for i in range(span):
        clicks = as_num(rows[i][clk_i])
        if clicks is not None:
            totals.setdefault(str(rows[i][stu_i]), 0.0)
            totals[str(rows[i][stu_i])] += clicks
    top_students = sorted(totals, key=lambda s: (-totals[s], s))
    n_students = abs_count(6, len(top_students))

    # each student's offering set + per-offering weeks with the most assessed
    # items due (from assessments.week_due)
    enrollment_state = state.state.get("enrollments")
    assess_state = state.state.get("assessments")
    offerings_of: dict[str, set] = {}
    if enrollment_state:
        e_stu = column_index("enrollments", "student_id")
        e_off = column_index("enrollments", "offering_id")
        for row in enrollment_state["rows"][: enrollment_state["n_orig"]]:
            offerings_of.setdefault(str(row[e_stu]), set()).add(str(row[e_off]))
    weeks_due: dict[str, list] = {}
    if assess_state:
        a_off = column_index("assessments", "offering_id")
        a_wk = column_index("assessments", "week_due")
        for row in assess_state["rows"][: assess_state["n_orig"]]:
            weeks_due.setdefault(str(row[a_off]), []).append(as_int(row[a_wk]))

    candidates_by_week: dict[tuple, list] = {}
    for i in range(span):
        clicks = as_num(rows[i][clk_i])
        if clicks is None:
            continue
        lookup = weeks.get(str(rows[i][dat_i]))
        if not lookup:
            continue
        candidates_by_week.setdefault((str(rows[i][stu_i]), str(rows[i][off_i]), lookup[1]), [])
        candidates_by_week[(str(rows[i][stu_i]), str(rows[i][off_i]), lookup[1])].append(i)

    for student in top_students[:n_students]:
        # heaviest (offering, week) PAIR = the offering-week with the most
        # graded items due (ties -> lowest offering, then lowest week).
        # AUDIT NOTE: pooling across offerings broke this — week 6 of 2025A
        # (November) and week 6 of 2025B (March) share a NUMBER, so one
        # student's "burst" landed one day per term and was undetectable by
        # any temporal rule. A burst lives in ONE offering, one term.
        burden_pair: dict[tuple, int] = {}
        for offering in offerings_of.get(student, set()):
            for wk in weeks_due.get(offering, []):
                if wk is not None:
                    burden_pair[(offering, wk)] = burden_pair.get((offering, wk), 0) + 1
        if not burden_pair:
            continue
        ordered_pairs = sorted(burden_pair.items(), key=lambda kv: (-kv[1], kv[0]))
        heavy_off, heavy_wk, pool = None, None, []
        for (off_kv, wk_kv), _cnt in ordered_pairs:
            rows_for_pair = []
            for (s_id, o_id, w_kv), idxs in candidates_by_week.items():
                if s_id == student and o_id == off_kv and w_kv == wk_kv:
                    rows_for_pair.extend(idxs)
            rows_for_pair = [i for i in rows_for_pair if i not in state.used_activity]
            if len(rows_for_pair) >= 2:
                heavy_off, heavy_wk, pool = off_kv, wk_kv, rows_for_pair
                break
            if not heavy_off and rows_for_pair:
                heavy_off, heavy_wk = off_kv, wk_kv
        # AUDIT NOTE: a bot needs >=2 planting days to be a burst; a student
        # whose heavy week had only ONE logged day (low-activity students have
        # rows only on days they actually clicked) got a single-day plant in
        # the first full run and was then undetectable by the cleaner. Rule
        # now stated: pick the heaviest offering-week that HAS >=2 observed
        # rows for this student.
        if not pool:
            continue
        chosen = sample_rows(len(pool), min(state.rng.randint(2, 3), len(pool)))
        for j in chosen:
            i = pool[j]
            state.used_activity.add(i)
            plant("activity", i, "clicks", str(state.rng.randint(20000, 40000)), 9,
                  "bot-burst", note=f"2-3-day burst in student {student}'s heaviest exam week")

    # -- 9c -- contextual reading-week spike --------------------------------
    # mid-sized offering by activity volume: sort offerings by row count and
    # pick the median one (deterministic, no 'biggest or smallest' bias).
    sizes: dict[str, int] = {}
    for i in range(span):
        sizes.setdefault(str(rows[i][off_i]), 0)
        sizes[str(rows[i][off_i])] += 1
    if not sizes:
        return
    ranked = sorted(sizes.items(), key=lambda kv: (kv[1], kv[0]))
    mid_offering = ranked[len(ranked) // 2][0]
    pool = []
    for i in range(span):
        if i in state.used_activity:
            continue
        if str(rows[i][off_i]) != mid_offering:
            continue
        lookup = weeks.get(str(rows[i][dat_i]))
        if not lookup or lookup[1] != 7:
            continue
        if as_num(rows[i][clk_i]) is None:
            continue
        pool.append(i)
    for i in pool:
        current = as_num(rows[i][clk_i])
        boosted = int(round(current * state.rng.uniform(7.0, 9.0)))
        state.used_activity.add(i)
        plant("activity", i, "clicks", str(boosted), 9, "reading-week-spike",
              note=f"~8x normal activity in week 7 of offering {mid_offering}")


# --------------------------------------------------------------------------
# BLOCK 10 -- ORPHAN FOREIGN KEYS (dependency: attendance, submissions)
# --------------------------------------------------------------------------
# Story: rows arrived from a batch job referencing things that were deleted
# upstream. The joins go quiet -- these orphans simply never match.
# IDs are 999999 + i, i = 1, 2, ... (per table).
# --------------------------------------------------------------------------

def block10_orphan_fks():
    attend = state.state.get("attendance")
    if attend and attend["n_orig"]:
        lec_i = column_index("attendance", "lecture_id")
        targets = sample_rows(attend["n_orig"], abs_count(25, attend["n_orig"]))
        for k, i in enumerate(targets, start=1):
            plant("attendance", i, "lecture_id", str(999999 + k), 10,
                  "orphan-lecture", note=f"lecture_id={999999 + k} does not exist")

    subs = state.state.get("submissions")
    if subs and subs["n_orig"]:
        asm_i = column_index("submissions", "assessment_id")
        candidates = sample_rows(subs["n_orig"], abs_count(15, subs["n_orig"]))
        for k, i in enumerate(candidates, start=1):
            plant("submissions", i, "assessment_id", str(999999 + k), 10,
                  "orphan-assessment", note=f"assessment_id={999999 + k} does not exist")
