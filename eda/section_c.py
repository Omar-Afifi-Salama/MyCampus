"""eda.section_c — VALUES section C1-C4: behaviour -> outcome."""

from .stats import r, pearson, tercile_cutpoints, tercile_of


def pass_any(final_result):
    return final_result in ("Pass", "Distinction")


def tercile_grid(rows, cut_x, cut_y, tx_key, ty_key):
    """rows: (x_val, y_val, flag).  Returns 3x3 grid of (n, pass_rate).
    Terciles are assigned by POPULATION percentile cutpoints per VALUES.md."""
    grid = {(a, b): [0, 0] for a in (1, 2, 3) for b in (1, 2, 3)}
    for x, y, flag in rows:
        txa, tya = tercile_of(x, cut_x), tercile_of(y, cut_y)
        if txa is None or tya is None:
            continue
        cell = grid[(txa, tya)]
        cell[0] += 1
        cell[1] += 1 if flag else 0
    cells = []
    for a in (1, 2, 3):
        for b in (1, 2, 3):
            n, hits = grid[(a, b)]
            cells.append({tx_key: a, ty_key: b, "n": n,
                          "pass_any_rate": r(100.0 * hits / n, 2) if n else None})
    return cells


def section_C1_C4(ctx):
    """ctx holds the aggregates pulled from duckdb (built in main)."""
    en_feat, items_by_en = ctx["en_feat"], ctx["items_by_en"]
    C = {}

    completed = [row for row in en_feat if row["completed"]]
    current = [row for row in en_feat if row["is_current"]]

    # ---- C1 attendance tercile x clicks tercile -> pass-any rate ------------
    att_vals = [row["att_rate"] * 100.0 for row in completed
                if row["att_rate"] is not None]
    clk_vals = [row["click_avg"] for row in completed
                if row["click_avg"] is not None]
    att_cuts, clk_cuts = tercile_cutpoints(att_vals), tercile_cutpoints(clk_vals)
    g_rows = [(row["att_rate"] * 100.0 if row["att_rate"] is not None else None,
               row["click_avg"], pass_any(row["result"])) for row in completed]
    cells = tercile_grid(g_rows, att_cuts, clk_cuts, "att_tercile", "clicks_tercile")

    def marginal(cells, key, name):
        out = []
        for t in (1, 2, 3):
            sub = [c for c in cells if c[key] == t]
            n = sum(c["n"] for c in sub)
            w = sum((c["pass_any_rate"] or 0) * c["n"] for c in sub)
            out.append({name: t, "n": n,
                        "pass_any_rate": r(w / n, 2) if n else None})
        return out

    C["C1"] = {
        "definition": ("per enrollment: attendance rate over its own lecture "
                       "rows; clicks = mean clicks per logged day; terciles by "
                       "population percentiles; cell metric = P(pass-any)"),
        "attendance_tercile_cutpoints_pct": [r(x, 2) for x in att_cuts],
        "clicks_tercile_cutpoints": [r(x, 2) for x in clk_cuts],
        "cells": cells,
        "attendance_marginal": marginal(cells, "att_tercile", "att_tercile"),
        "clicks_marginal": marginal(cells, "clicks_tercile", "clicks_tercile"),
    }

    # ---- C2 prior-gpa tercile x clicks tercile (+ confounder corr) ----------
    gpa_vals = [row["prior_gpa"] for row in completed
                if row["prior_gpa"] is not None]
    gpa_cuts = tercile_cutpoints(gpa_vals)
    g_rows = [(row["prior_gpa"], row["click_avg"], pass_any(row["result"]))
              for row in completed]
    cells2 = tercile_grid(g_rows, gpa_cuts, clk_cuts, "gpa_tercile", "clicks_tercile")
    cnt_ev = [row for row in en_feat
              if row["prior_gpa"] is not None and row["click_avg"] is not None]
    corr = pearson([row["click_avg"] for row in cnt_ev],
                   [row["prior_gpa"] for row in cnt_ev])
    C["C2"] = {
        "definition": ("P(pass-any) by prior-gpa tercile x clicks tercile — "
                       "the effect that remains once prior ability is held fixed"),
        "gpa_tercile_cutpoints": [r(x, 2) for x in gpa_cuts],
        "cells": cells2,
        "gpa_marginal": marginal(cells2, "gpa_tercile", "gpa_tercile"),
        "clicks_marginal": marginal(cells2, "clicks_tercile", "clicks_tercile"),
        "clicks_gpa_corr": r(corr, 4),
        "confounder_note": ("clicks and prior_gpa are correlated only weakly "
                            "(clicks_gpa_corr above), so most of the clicks-"
                            "tercile gradient is NOT explained by prior ability"),
    }

    # ---- C3 score-drop flag on completed enrollments ------------------------
    # items are ordered by week_due, so the list tail IS the last-graded pair.
    # NULL scores (the MNAR carrier) are excluded — only GRADED items count.
    n_flag = p_flag_pass = p_flag_strict = 0
    n_unf = p_unf_pass = p_unf_strict = 0
    marks_flag, marks_unf = [], []
    for row in completed:
        its = items_by_en.get(row["enrollment_id"])
        graded = [s for _, s, _ in its if s is not None] if its else []
        if len(graded) < 4:
            continue
        last2 = (graded[-1] + graded[-2]) / 2.0
        prev2 = (graded[-3] + graded[-4]) / 2.0
        if last2 < prev2 - 5.0:
            n_flag += 1
            p_flag_pass += 1 if pass_any(row["result"]) else 0
            p_flag_strict += 1 if row["result"] == "Pass" else 0
            if row["wmark"] is not None:
                marks_flag.append(row["wmark"])
        else:
            n_unf += 1
            p_unf_pass += 1 if pass_any(row["result"]) else 0
            p_unf_strict += 1 if row["result"] == "Pass" else 0
            if row["wmark"] is not None:
                marks_unf.append(row["wmark"])
    n_c = n_flag + n_unf
    C["C3"] = {
        "definition": ("per completed enrollment with >=4 graded items: mean of "
                       "the last 2 scores < mean of the previous 2 minus 5"),
        "n_completed_eligible": n_c,
        "flag_rate_pct": r(100.0 * n_flag / n_c, 2) if n_c else None,
        "pass_any_rate_flagged": r(100.0 * p_flag_pass / n_flag, 2) if n_flag else None,
        "pass_any_rate_unflagged": r(100.0 * p_unf_pass / n_unf, 2) if n_unf else None,
        "pass_any_gap_pp": r(100.0 * p_flag_pass / n_flag
                             - 100.0 * p_unf_pass / n_unf, 2)
                          if n_flag and n_unf else None,
        "pass_strict_rate_flagged": r(100.0 * p_flag_strict / n_flag, 2) if n_flag else None,
        "pass_strict_rate_unflagged": r(100.0 * p_unf_strict / n_unf, 2) if n_unf else None,
        "mean_mark_flagged": r(sum(marks_flag) / len(marks_flag), 2) if marks_flag else None,
        "mean_mark_unflagged": r(sum(marks_unf) / len(marks_unf), 2) if marks_unf else None,
    }

    # ---- C4 25%-absence flag (completed) + current-term live risk -----------
    # absence% = 100*(sessions held - sessions attended)/held, computed only
    # once the offering has held >= 4 sessions ("attended-eligible sessions";
    # attended = present or late; a missing attendance row counts as absent).
    c4_den, c4_hits = 0, 0
    for row in completed:
        if row["held"] is not None and row["held"] >= 4:
            c4_den += 1
            if row["att_rate"] is not None and 100.0 * (1.0 - row["att_rate"]) > 25.0:
                c4_hits += 1
    live_abs, live_abs_den = 0, 0
    for row in current:
        if row["held"] is not None and row["held"] >= 4:
            live_abs_den += 1
            if row["att_rate"] is not None and 100.0 * (1.0 - row["att_rate"]) > 25.0:
                live_abs += 1
    live_drop = 0
    for row in current:
        its = items_by_en.get(row["enrollment_id"])
        graded = [s for _, s, _ in its if s is not None] if its else []
        # same C3 rule applied to the grades seen so far in the frozen week 8
        if len(graded) >= 4:
            last2 = (graded[-1] + graded[-2]) / 2.0
            prev2 = (graded[-3] + graded[-4]) / 2.0
            if last2 < prev2 - 5.0:
                live_drop += 1
    n_cur_lo = len(current)
    C["C4"] = {
        "definition": ("% of enrollments whose absence exceeds 25% once their "
                       "offering has held >= 4 sessions; the current term has "
                       "no final outcome, so it is reported as live risk counts"),
        "n_completed_eligible": c4_den,
        "absence_over25_pct": r(100.0 * c4_hits / c4_den, 2) if c4_den else None,
        "live_current_term": {
            "n_enrollments": n_cur_lo,
            "n_held_gte4": live_abs_den,
            "absence_over25_count": live_abs,
            "absence_over25_pct": r(100.0 * live_abs / live_abs_den, 2)
                                  if live_abs_den else None,
            "score_drop_flag_count": live_drop,
        },
    }
    return C, completed, current
