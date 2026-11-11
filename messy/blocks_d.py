"""Block 8: missing cells -- MCAR / MAR / MNAR, the heart of the block set."""

from __future__ import annotations

import math

from . import state
from .state import as_num, column_index, pct_count, plant, sample_rows


def sigmoid(z):
    """Numerically stable logistic function: p = 1 / (1 + exp(-z)).

    Used literally for the MNAR block: p(missing) = sigmoid((55 - score)/6).
    A score of 55 -> p = 0.5; low scores -> p near 1; high scores -> near 0.
    """
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)

# --------------------------------------------------------------------------
# BLOCK 8 -- MISSING CELLS (MCAR / MAR / MNAR) -- the heart of the block set
# --------------------------------------------------------------------------
# 8a MCAR: ~1.5% of wellbeing sleep/stress/mood cells blanked uniformly.
#     (Uniform by construction -> Fully At Random, nothing predicts it.)
# 8b MAR+: imd_band goes blank for ~28% of students who are campus_resident
#     OR commute > 25 min -- missingness depends on OTHER observed fields.
#     wellbeing active_minutes goes blank for ~35% of device=='B' rows -- an
#     app bug tied to the phone brand, again observed-covariate driven.
# 8c MNAR: submissions.score goes blank with p = sigmoid((55 - score)/6).
#     LOW scores vanish much more often (~18% overall), so any 'average'
#     computed on what remains is biased. The honest lesson: you cannot fix
#     MNAR by relabelling the blanks -- and you can only SEE it if you know
#     this formula, which is what gets logged.
# --------------------------------------------------------------------------

def block8_missing_cells():
    well = state.state.get("wellbeing")
    if well and well["n_orig"]:
        rows = well["rows"]
        # 8a -- MCAR over sleep/stress/mood cells (skip cells already blank)
        mcar_cols = ["sleep_hours", "stress_level", "mood"]
        cells = []
        for i in range(well["n_orig"]):
            for c in mcar_cols:
                cell_index = column_index("wellbeing", c)
                if str(rows[i][cell_index]).strip() != "":
                    cells.append((i, c))
        k = pct_count(len(cells), 0.015)
        for i, c in [cells[j] for j in sample_rows(len(cells), k)]:
            plant("wellbeing", i, c, "", 8, "mcar-blank",
                  note="blanked uniformly at random (MCAR)")

        # 8b -- MAR on active_minutes: depends on device (observed covariate)
        device_idx = column_index("wellbeing", "device")
        amc = column_index("wellbeing", "active_minutes")
        for i in range(well["n_orig"]):
            if str(rows[i][device_idx]).strip() == "B" and str(rows[i][amc]).strip() != "":
                if state.rng.random() < 0.35:
                    plant("wellbeing", i, "active_minutes", "", 8,
                          "mar-device-b", note="blank tied to device=='B' (app bug)")

    students = state.state.get("students")
    if students and students["n_orig"]:
        rows = students["rows"]
        # 8b -- MAR on imd_band: depends on campus_resident / commute_minutes
        imd_i = column_index("students", "imd_band")
        res_i = column_index("students", "campus_resident")
        com_i = column_index("students", "commute_minutes")
        for i in range(students["n_orig"]):
            if str(rows[i][imd_i]).strip() == "":
                continue
            qualifies = (
                str(rows[i][res_i]).strip().lower() == "true"
                or (as_num(rows[i][com_i]) or 0) > 25
            )
            if qualifies and state.rng.random() < 0.28:
                plant("students", i, "imd_band", "", 8, "mar-imd-band",
                      note="blank tied to campus_resident/commute>25 (observed fields)")

    subs = state.state.get("submissions")
    if subs and subs["n_orig"]:
        rows = subs["rows"]
        # 8c -- MNAR on scores: p = sigmoid((55 - score)/6), literally.
        sci = column_index("submissions", "score")
        vanished = []
        for i in range(subs["n_orig"]):
            score_value = as_num(rows[i][sci])   # pristine here (first touch)
            if score_value is None:
                continue
            p_missing = sigmoid((55.0 - score_value) / 6.0)
            if state.rng.random() < p_missing:
                vanished.append(i)
        if not vanished and rows:
            # tiny-fixture safety net: force the single lowest pristine score
            # to vanish so the MNAR lesson always appears at small scale.
            scored = [
                (as_num(r[sci]), i) for i, r in enumerate(rows[: subs["n_orig"]])
                if as_num(r[sci]) is not None
            ]
            if scored:
                vanished = [min(scored)[1]]
        for i in vanished:
            plant("submissions", i, "score", "", 8, "mnar-low-score",
                  note="p = sigmoid((55 - score)/6): low scores vanish much more often")
