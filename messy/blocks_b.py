"""Block 5: duplicates (activity exact, submissions conflicting)."""

from __future__ import annotations

from . import state
from .state import add_entry, as_num, column_index, pct_count, sample_rows

# --------------------------------------------------------------------------
# BLOCK 5 -- DUPLICATES (uniqueness: activity exact, submissions conflicting)
# --------------------------------------------------------------------------
# Story A: the VLE log flushed twice -- whole rows appear twice with a fresh
# activity_id but every other field identical (exact duplicates).
# Story B: the marker's desk re-recorded a hand-in -- same assessment and
# student, different score (conflicting duplicates).
# The (student, offering) dedupe lesson stays on activity + submissions only;
# enrollments carries a primary key, so it is left alone.
# --------------------------------------------------------------------------

def block5_duplicates():
    inserted = {"activity": 0, "submissions": 0}

    acts = state.state.get("activity")
    if acts and acts["n_orig"]:
        id_idx = column_index("activity", "activity_id")
        n = pct_count(acts["n_orig"], 0.004)
        for k, i in enumerate(sample_rows(acts["n_orig"], n), start=1):
            src_id = acts["rows"][i][id_idx]
            new_id = f"{src_id}*DUP{k}"
            new_row = list(acts["rows"][i])
            new_row[id_idx] = new_id
            acts["rows"].append(new_row)
            inserted["activity"] += 1
            add_entry(
                5, "exact-duplicate", "activity",
                f"activity_id={new_id}", "*row*",
                f"exact copy of activity_id={src_id} (all other fields identical)",
                "duplicate row appended",
                note=(
                    f"source_key=activity_id={src_id}; "
                    f"duplicate_key=activity_id={new_id}"
                ),
            )

    subs = state.state.get("submissions")
    if subs and subs["n_orig"]:
        si = column_index("submissions", "submission_id")
        ai = column_index("submissions", "assessment_id")
        stu = column_index("submissions", "student_id")
        sci = column_index("submissions", "score")
        candidates = [
            i for i in range(subs["n_orig"]) if as_num(subs["rows"][i][sci]) is not None
        ]
        n = pct_count(subs["n_orig"], 0.003)
        picks = [candidates[j] for j in sample_rows(len(candidates), min(n, len(candidates)))]
        for k, i in enumerate(picks, start=1):
            src = subs["rows"][i]
            src_id = src[si]
            new_id = f"{src_id}*CD{k}"
            old_score = as_num(src[sci])
            delta = state.rng.choice([-15, -11, -7, -4, 4, 7, 11, 15])
            new_score = max(0.0, min(100.0, old_score + delta))
            if new_score == old_score:      # anchor at a boundary
                new_score = 100.0 - old_score
            new_row = list(src)
            new_row[si] = new_id
            new_row[sci] = f"{new_score:g}"
            subs["rows"].append(new_row)
            inserted["submissions"] += 1
            add_entry(
                5, "conflicting-duplicate", "submissions",
                f"submission_id={new_id}", "score",
                src[sci], f"{new_score:g}",
                note=(
                    f"source_key=submission_id={src_id} "
                    f"(assessment_id={src[ai]}, student_id={src[stu]}); "
                    f"duplicate_key=submission_id={new_id}"
                ),
            )
    return inserted
