"""Blocks 11-12: broken weight sums and backdated submissions.

Two VALIDITY blocks that break cross-row / cross-table CONSISTENCY rather
than single cells: a weight vector that no longer sums to 100 (you only see
it by aggregating the assessments table), and a submission dated BEFORE the
assessment it belongs to was even assigned (you only see it by joining
submissions -> assessments -> course_offerings -> terms).
"""

from __future__ import annotations

import json
from datetime import date, timedelta

from . import state
from .state import (
    abs_count,
    as_int,
    as_num,
    column_index,
    sample_rows,
    add_entry,
)

# --------------------------------------------------------------------------
# BLOCK 11 -- WEIGHT SUMS BREAK (validity/consistency: assessments)
# --------------------------------------------------------------------------
# Story: a curriculum tweak edited the FINAL exam's weight (20 -> 12) in a
# few offerings' forms but nobody re-balanced the rest, so those offerings'
# assessment weights now sum to 92 instead of 100. No single cell is wrong:
# the vector is. Quantity: 4 completed-term offerings (floored to 1 so the
# tiny fixture fires too). Each change is logged as ONE per-offering entry
# whose 'original' / 'planted' carry the per-item weight maps as JSON.
# --------------------------------------------------------------------------

def block11_weight_sums():
    assess = state.state.get("assessments")
    co = state.state.get("course_offerings")
    terms = state.state.get("terms")
    if not assess or not assess["n_orig"] or not co or not terms:
        return
    # completed terms = every term except the frozen "current" one
    tid_i = column_index("terms", "term_id")
    cur_i = column_index("terms", "is_current")
    completed = {str(row[tid_i]).strip()
                 for row in terms["rows"][: terms["n_orig"]]
                 if str(row[cur_i]).strip().lower() == "false"}
    oid_i = column_index("course_offerings", "offering_id")
    ot_i = column_index("course_offerings", "term_id")
    # completed terms = every term except the frozen "current" one.
    # AUDIT NOTE: we target the CURRENT term's offerings (2026A).  The
    # Phase-2 canonical Assessments table keeps one representative row per
    # course from the most recent (live) offering — a break in an older or
    # completed term would be invisible there, and the manual's weight
    # check runs on this table.  Weights are syllabus data, so the repair
    # applies to the live term exactly like to completed ones.
    current = {str(row[tid_i]).strip()
               for row in terms["rows"][: terms["n_orig"]]
               if str(row[cur_i]).strip().lower() == "true"}
    completed_offerings = sorted(
        {str(row[oid_i]).strip() for row in co["rows"][: co["n_orig"]]
         if str(row[ot_i]).strip() in current})
    n_pick = abs_count(4, len(completed_offerings))
    if not n_pick:
        return

    off_i = column_index("assessments", "offering_id")
    aid_i = column_index("assessments", "assessment_id")
    typ_i = column_index("assessments", "assessment_type")
    wt_i = column_index("assessments", "weight_pct")
    rows = assess["rows"]

    for offering in [completed_offerings[j]
                     for j in sample_rows(len(completed_offerings), n_pick)]:
        items = [(i, str(rows[i][aid_i]).strip(), str(rows[i][typ_i]).strip(),
                  as_int(rows[i][wt_i]))
                 for i in range(assess["n_orig"])
                 if str(rows[i][off_i]).strip() == offering]
        if not items:
            continue
        # the FINAL exam takes the cut: type contains "exam" (final_exam /
        # exam), highest weight, ties -> lowest assessment_id. Fallback:
        # the heaviest item in the offering.
        exam_rows = [t for t in items if "exam" in t[2].lower() and t[3]]
        pool = exam_rows or [t for t in items if t[3]]
        if not pool:
            continue
        target = sorted(pool, key=lambda t: (-t[3], t[1]))[0]
        i, aid, _typ, weight = target
        planted_weight = weight - 8
        if planted_weight < 0:
            continue          # defensive: never invent a negative weight
        original_map = {t[1]: t[3] for t in items if t[3] is not None}
        rows[i][wt_i] = str(planted_weight)
        state.touched.add("assessments")
        planted_map = dict(original_map)
        planted_map[aid] = planted_weight
        add_entry(
            11, "weight-sum-break", "assessments", offering, "weight_pct",
            json.dumps(original_map, separators=(",", ":"), sort_keys=True),
            json.dumps(planted_map, separators=(",", ":"), sort_keys=True),
            note=(f"FINAL exam {aid} {weight}->{planted_weight}; "
                  f"weights sum to {sum(planted_map.values())}"),
        )


# --------------------------------------------------------------------------
# BLOCK 12 -- BACKDATED SUBMISSIONS (validity/date-sequence: submissions)
# --------------------------------------------------------------------------
# Story: an import back-filled a batch of records using the wrong clock, so a
# few hand-ins are dated BEFORE the assessment was even assigned. Due-week
# math (the SAME convention the cleaner uses): due = term start +
# 7*(week_due-1) + 4 days (Friday of week_due); the planted date is 10 days
# before that due week's Monday (term start + 7*(week_due-1) - 10).
# Quantity: ~40 completed-term submissions that still carry a score (floored
# to 1 for the tiny fixture). Candidates keep the first-touch-pristine rule:
# rows block 4 already re-formatted (EU dates) are skipped, so the value we
# log IS the pristine ISO date.
# --------------------------------------------------------------------------

def block12_backdated_submissions():
    subs = state.state.get("submissions")
    assess = state.state.get("assessments")
    co = state.state.get("course_offerings")
    terms = state.state.get("terms")
    if not (subs and subs["n_orig"] and assess and assess["n_orig"]
            and co and co["n_orig"] and terms and terms["n_orig"]):
        return
    # terms calendar: term_id -> (start date, is completed)
    starts, completed = {}, set()
    tid_i = column_index("terms", "term_id")
    sd_i = column_index("terms", "start_date")
    cur_i = column_index("terms", "is_current")
    for row in terms["rows"][: terms["n_orig"]]:
        try:
            starts[str(row[tid_i]).strip()] = date.fromisoformat(
                str(row[sd_i]).strip())
        except (ValueError, TypeError):
            continue
        if str(row[cur_i]).strip().lower() == "false":
            completed.add(str(row[tid_i]).strip())
    # offering -> term, assessment -> (offering, week_due)
    off_term = {}
    oid_i = column_index("course_offerings", "offering_id")
    ot_i = column_index("course_offerings", "term_id")
    for row in co["rows"][: co["n_orig"]]:
        off_term[str(row[oid_i]).strip()] = str(row[ot_i]).strip()
    assess_meta = {}
    a_i = column_index("assessments", "assessment_id")
    ao_i = column_index("assessments", "offering_id")
    aw_i = column_index("assessments", "week_due")
    for row in assess["rows"][: assess["n_orig"]]:
        assess_meta[str(row[a_i]).strip()] = (
            str(row[ao_i]).strip(), as_int(row[aw_i]))

    sub_i = column_index("submissions", "submission_id")
    aid_i = column_index("submissions", "assessment_id")
    dt_i = column_index("submissions", "submitted_on")
    sc_i = column_index("submissions", "score")
    candidates = []
    for i in range(subs["n_orig"]):
        row = subs["rows"][i]
        if as_num(row[sc_i]) is None:
            continue                    # block 8 may have vanished the score
        meta = assess_meta.get(str(row[aid_i]).strip())
        if meta is None or meta[1] is None:
            continue                    # orphan FK (block 10) or no week_due
        if off_term.get(meta[0]) not in completed:
            continue                    # completed terms only
        try:
            date.fromisoformat(str(row[dt_i]).strip())
        except (ValueError, TypeError):
            continue                    # EU-format (block 4): not first-touch
        candidates.append(i)
    n_pick = abs_count(40, len(candidates))
    if not n_pick:
        return
    for i in [candidates[j] for j in sample_rows(len(candidates), n_pick)]:
        row = subs["rows"][i]
        offering, week_due = assess_meta[str(row[aid_i]).strip()]
        term_start = starts[off_term[offering]]
        week_start = term_start + timedelta(days=7 * (week_due - 1))
        planted = (week_start - timedelta(days=10)).isoformat()
        state.plant("submissions", i, "submitted_on", planted, 12,
                    "backdated-submission",
                    note="submitted before it was assigned")
