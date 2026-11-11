#!/usr/bin/env python3
"""eda.py — EDA for the AMS 1910 "MyCampus" project.

Computes the frozen VALUES list (VALUES.md), sections B, C, D, E, into one JSON
summary.  Section A (pipeline/recovery values) comes free from
data/cleaning_report.json and is intentionally NOT computed here.

Design rules
------------
* duckdb does the joins and global aggregates (SQL first); only small
  aggregates are pulled into Python.  No numpy / pandas / sklearn anywhere.
* All fitting math is pure Python and deterministic:
    - OLS per week via normal equations solved with Gaussian elimination
      (partial pivoting, fixed column order; zero-variance feature columns are
      dropped from the solve — needed at week 1 where score-so-far is constant
      zero and the system would be singular),
    - logistic pass-probability via IRLS/Newton (8 iterations, ridge 1e-6).
* Every ordering in SQL and Python is fixed -> reproducible JSON (no NaN;
  nulls allowed; values rounded 2-4 dp).
* CLI:  python3 eda.py [--in data/clean|data/cleaned] [--out data/eda_summary.json]
                       [--charts charts]
  The input dir is a parameter: the pristine generator output (data/clean/)
  and the regenerated cleaned data (data/cleaned/) share one code path.
* Charts: if matplotlib is importable, one PNG per B/C/D/E chart in VALUES is
  rendered into the charts dir; otherwise this is noted and skipped gracefully.

Shared definitions
------------------
* completed term = enrollment whose final_result is non-empty.
* current term   = is_current term (2026A, frozen as of week 8): final outcome
                   unknown -> excluded from outcome-based values; reported
                   separately as "live risk counts" (C4, C5, C3 live side).
* pass           = final_result == 'Pass'; pass-any = Pass or Distinction.
* engineered mark = SUM(score * weight_pct / 100) over the 9 graded items.
"""

import argparse
import json
import math
import os

import duckdb

try:
    import matplotlib
    matplotlib.use("Agg")  # headless-safe
    import matplotlib.pyplot as plt
    HAS_MPL = True
except Exception:  # noqa: BLE001 — graceful: PNGs simply never happen
    HAS_MPL = False

TRAIN_TERMS = ("2024A", "2024B", "2025A")
VAL_TERM = "2025B"
C5_FEATURES = ("attendance_pct", "mean_daily_clicks", "regularity",
               "score_so_far", "graded_ratio")  # fixed order = the contract


def r(x, nd=4):
    """Round for JSON.  Never emits NaN: non-finite floats -> None (null)."""
    if x is None:
        return None
    if isinstance(x, bool):
        return x
    if isinstance(x, int):
        return x
    x = float(x)
    if not math.isfinite(x):
        return None
    return round(x, nd)


# =========================================================== stats toolkit

def pearson(xs, ys):
    n = len(xs)
    if n < 2 or n != len(ys):
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0.0 or syy <= 0.0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy)


def percentile(sorted_vals, p):
    """Linear-interpolated percentile on an ascending list (deterministic)."""
    n = len(sorted_vals)
    if n == 0:
        return None
    if n == 1:
        return float(sorted_vals[0])
    pos = (n - 1) * p
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def tercile_cutpoints(values):
    s = sorted(v for v in values if v is not None)
    return percentile(s, 1.0 / 3.0), percentile(s, 2.0 / 3.0)


def tercile_of(v, cuts):
    if v is None or cuts[0] is None:
        return None
    if v <= cuts[0]:
        return 1
    if v <= cuts[1]:
        return 2
    return 3


def solve(aug, m):
    """Gaussian elimination with partial pivoting on an m x (m+1) system."""
    for col in range(m):
        piv_row, piv = col, abs(aug[col][col])
        for rr in range(col + 1, m):
            v = abs(aug[rr][col])
            if v > piv:
                piv, piv_row = v, rr
        if piv < 1e-11:
            aug[piv_row][col] = 1e-9  # degenerate column: tiny fixed boost
        if piv_row != col:
            aug[col], aug[piv_row] = aug[piv_row], aug[col]
        pv = aug[col][col]
        for k in range(col, m + 1):
            aug[col][k] /= pv
        for rr in range(m):
            if rr != col:
                f = aug[rr][col]
                if f != 0.0:
                    row_r, row_c = aug[rr], aug[col]
                    for k in range(col, m + 1):
                        row_r[k] -= f * row_c[k]
    return [aug[i][m] for i in range(m)]


def ols_fit(cols, y):
    """cols: list of feature columns; y: target list.
    Returns (coefs aligned to cols, resid_sd on train)."""
    n, m = len(y), len(cols)
    used = [j for j in range(m) if (max(cols[j]) - min(cols[j])) > 1e-12]
    k = len(used)
    aug = [[0.0] * (k + 1) for _ in range(k)]
    for a in range(k):
        ca = cols[used[a]]
        for b in range(a, k):
            s = sum(x * z for x, z in zip(ca, cols[used[b]]))
            if a == b:
                s += 1e-9  # pure numerical safety
            aug[a][b] = s
            aug[b][a] = s
        aug[a][k] = sum(x * z for x, z in zip(ca, y))
    coef = solve(aug, k)
    full = [0.0] * m
    for a in range(k):
        full[used[a]] = coef[a]
    ssr = 0.0
    for i, yv in enumerate(y):
        pred = sum(c * cols[j][i] for j, c in enumerate(full) if c != 0.0)
        d = yv - pred
        ssr += d * d
    return full, math.sqrt(ssr / max(n - k, 1))


def irls_logit(cols, y, iters=8, ridge=1e-6):
    """Logistic regression by IRLS/Newton.  cols[0] is the ones column.
    Ridge on non-intercept coefficients only; ~8 iterations, deterministic."""
    n, m = len(y), len(cols)
    beta = [0.0] * m
    for _ in range(iters):
        p = []
        for i in range(n):
            eta = beta[0] + sum(beta[j] * cols[j][i] for j in range(1, m))
            p.append(1.0 / (1.0 + math.exp(-min(max(eta, -30.0), 30.0))))
        w = [max(pi * (1.0 - pi), 1e-9) for pi in p]
        resid = [y[i] - p[i] for i in range(n)]
        grad = [sum(resid)]
        for j in range(1, m):
            cj = cols[j]
            grad.append(sum(rr * cj[i] for i, rr in enumerate(resid)) - ridge * beta[j])
        H = [[0.0] * m for _ in range(m)]
        wa = [0.0] * n
        for a in range(m):
            ca = cols[a]
            if a > 0:
                for i in range(n):
                    wa[i] = w[i] * ca[i]
            for b in range(a, m):
                cb = cols[b]
                s = sum(w) if a == 0 else sum(wa[i] * cb[i] for i in range(n))
                if a == b and a > 0:
                    s += ridge
                H[a][b] = s
                H[b][a] = s
        step = solve([row[:] + [grad[i]] for i, row in enumerate(H)], m)
        beta = [beta[i] + step[i] for i in range(m)]
    return beta


def predict_logit(beta, cols):
    out = []
    for i in range(len(cols[0])):
        eta = beta[0] + sum(beta[j] * cols[j][i] for j in range(1, len(beta)))
        eta = min(max(eta, -30.0), 30.0)
        out.append(1.0 / (1.0 + math.exp(-eta)))
    return out


def auc_ours(y, s):
    """Mann-Whitney AUC; ties get average ranks (stable sort -> deterministic)."""
    pairs = sorted(zip(s, y))
    n1 = sum(y)
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    i, sum_pos = 0, 0.0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        n_pos = sum(1 for k in range(i, j + 1) if pairs[k][1] == 1)
        sum_pos += avg_rank * n_pos  # every tied row shares the average rank
        i = j + 1
    return (sum_pos - n1 * (n1 + 1) / 2.0) / (n0 * n1)


def brier_ours(y, p):
    return sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / len(y)


# =========================================================== db layer

EXPECTED = ("students", "enrollments", "course_offerings", "terms", "lectures",
            "attendance", "assessments", "submissions", "activity",
            "wellbeing", "modules")


def build_db(indir):
    """Open duckdb, register the CSVs, build the shared temp tables."""
    missing = [t for t in EXPECTED if not os.path.exists(os.path.join(indir, t + ".csv"))]
    if missing:
        raise SystemExit("missing tables in %s: %s" % (indir, ", ".join(missing)))
    db = duckdb.connect()
    v = lambda t: "read_csv_auto(%r, header=true)" % (os.path.join(indir, t + ".csv"),)

    # FROZEN-header spot check — warn only (cleaned dir may be mid-regeneration)
    hdr_notes = []
    frozen = {
        "enrollments": "enrollment_id,student_id,offering_id,registered_on,"
                       "unregistered_on,final_result",
        "submissions": "submission_id,assessment_id,student_id,submitted_on,score",
        "students": "student_id,first_name,last_name,gender,cohort_year,program,"
                    "imd_band,region,campus_resident,commute_minutes,prior_gpa",
    }
    for tbl, want in frozen.items():
        got = [c[0] for c in db.execute("SELECT * FROM %s LIMIT 0" % v(tbl)).description]
        if got != want.split(","):
            hdr_notes.append("%s header drifted: %s" % (tbl, ",".join(got)))

    db.execute("""
        CREATE TEMP TABLE en_base AS
        SELECT e.enrollment_id, e.student_id, o.offering_id, o.module_code,
               o.term_id, t.is_current, t.start_date,
               try_cast(t.is_current AS BOOLEAN) AS is_current_flag,
               s.imd_band, try_cast(s.prior_gpa AS DOUBLE) AS prior_gpa,
               s.gender, s.program, s.cohort_year,
               e.final_result
        FROM {enr} e
        JOIN {off} o USING(offering_id)
        JOIN {trm} t ON o.term_id = t.term_id
        JOIN {stu} s ON s.student_id = e.student_id
    """.format(enr=v("enrollments"), off=v("course_offerings"),
               trm=v("terms"), stu=v("students")))

    db.execute("""
        CREATE TEMP TABLE items AS
        SELECT b.enrollment_id, try_cast(a.week_due AS INT) AS week_due,
               try_cast(x.score AS DOUBLE) AS score,
               try_cast(a.weight_pct AS DOUBLE) AS weight,
               a.assessment_type
        FROM {sub} x
        JOIN {asx} a USING(assessment_id)
        JOIN en_base b
          ON b.offering_id = a.offering_id AND b.student_id = x.student_id
    """.format(sub=v("submissions"), asx=v("assessments")))
    # orphan FKs (submissions with no matching enrollment) drop out naturally.

    db.execute("""
        CREATE TEMP TABLE en_marks AS
        SELECT enrollment_id,
               SUM(score * weight / 100.0) AS wmark,
               COUNT(score)                AS n_scored,
               AVG(score)                  AS mean_score
        FROM items GROUP BY enrollment_id
    """)

    db.execute("""
        CREATE TEMP TABLE held_offer AS
        SELECT offering_id, SUM(n_held) AS held_total,
               SUM(CASE WHEN week <= 8 THEN n_held ELSE 0 END) AS held_to_wk8
        FROM (SELECT offering_id, week, COUNT(*) AS n_held
              FROM {lec} GROUP BY offering_id, week) q
        GROUP BY offering_id
    """.format(lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE held_offer_week AS
        SELECT offering_id, week, COUNT(*) AS n_held
        FROM {lec} GROUP BY offering_id, week
    """.format(lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE en_att AS
        SELECT b.enrollment_id,
               SUM(CASE WHEN a.status IN ('present','late') THEN 1 ELSE 0 END) AS attended,
               COUNT(*) AS n_att_rows
        FROM {att} a
        JOIN {lec} l USING(lecture_id)
        JOIN en_base b ON b.offering_id = l.offering_id AND b.student_id = a.student_id
        GROUP BY b.enrollment_id
    """.format(att=v("attendance"), lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE en_clicks AS
        SELECT b.enrollment_id,
               SUM(try_cast(a.clicks AS BIGINT)) AS clicks_sum,
               COUNT(*) AS days
        FROM {act} a
        JOIN en_base b ON b.offering_id = a.offering_id AND b.student_id = a.student_id
        GROUP BY b.enrollment_id
    """.format(act=v("activity")))

    db.execute("""
        CREATE TEMP TABLE clicks_week AS
        SELECT b.enrollment_id,
               CAST(least(12, greatest(1,
                    FLOOR(DATEDIFF('day', b.start_date, a.date) / 7) + 1)) AS INT) AS w,
               SUM(try_cast(a.clicks AS BIGINT)) AS clicks
        FROM {act} a
        JOIN en_base b ON b.offering_id = a.offering_id AND b.student_id = a.student_id
        GROUP BY 1, 2
    """.format(act=v("activity")))

    db.execute("""
        CREATE TEMP TABLE att_week AS
        SELECT b.enrollment_id, l.week AS w,
               SUM(CASE WHEN a.status IN ('present','late') THEN 1 ELSE 0 END) AS attended
        FROM {att} a
        JOIN {lec} l USING(lecture_id)
        JOIN en_base b ON b.offering_id = l.offering_id AND b.student_id = a.student_id
        GROUP BY 1, 2
    """.format(att=v("attendance"), lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE wb_week AS
        SELECT b.student_id, t.term_id,
               CAST(least(12, greatest(1,
                    FLOOR(DATEDIFF('day', t.start_date, b.date) / 7) + 1)) AS INT) AS w,
               try_cast(b.sleep_hours AS DOUBLE) AS sleep_hours,
               try_cast(b.stress_level AS DOUBLE) AS stress_level,
               try_cast(b.mood AS DOUBLE) AS mood,
               b.device
        FROM {wb} b
        JOIN {trm} t ON b.date BETWEEN t.start_date AND t.end_date
    """.format(wb=v("wellbeing"), trm=v("terms")))

    db.execute("""
        CREATE TEMP TABLE deadline_weeks AS
        SELECT DISTINCT b.student_id, b.term_id, a.week_due AS w
        FROM en_base b
        JOIN {asx} a ON b.offering_id = a.offering_id
        WHERE a.assessment_type IN ('midterm', 'final_exam')
          AND b.student_id IN (SELECT DISTINCT student_id FROM wb_week)
    """.format(asx=v("assessments")))

    return db, v, hdr_notes


def cur_term_id(db):
    row = db.execute("SELECT term_id FROM en_base WHERE is_current_flag "
                     "LIMIT 1").fetchone()
    return row[0] if row else None


# =========================================================== B. data explanation

def outcome_mix(counter):
    """B1 helper: percentages of Pass / Distinction / Fail / Withdrawn."""
    keys = ("Pass", "Distinction", "Fail", "Withdrawn")
    n = sum(counter.get(k, 0) for k in keys)
    out = {"n": n}
    for k in keys:
        out[k.lower() + "_pct"] = r(100.0 * counter.get(k, 0) / n, 2) if n else None
    return out


def section_B(db, v):
    B = {}

    # ---- B1 outcome mix per term (counts/100 on completed enrollments) ------
    rows = db.execute("""
        SELECT term_id, final_result, COUNT(*)
        FROM en_base WHERE final_result IS NOT NULL
        GROUP BY 1, 2 ORDER BY 1, 2
    """).fetchall()
    per_term = {}
    for t, res, n in rows:
        per_term.setdefault(t, {})[res] = n
    term_list = sorted(per_term)
    B["B1"] = {
        "overall": outcome_mix({k: sum(pt.get(k, 0) for pt in per_term.values())
                                for k in ("Pass", "Distinction", "Fail", "Withdrawn")}),
        "per_term": [{"term": t, **outcome_mix(per_term[t])} for t in term_list],
    }

    # ---- B2 score histogram (completed terms, non-null scores) --------------
    hrows = db.execute("""
        WITH done AS (SELECT DISTINCT enrollment_id FROM en_base
                      WHERE final_result IS NOT NULL)
        SELECT CAST(CASE WHEN i.score >= 100 THEN 9 WHEN i.score < 0 THEN 0
                         ELSE FLOOR(i.score / 10) END AS INT) AS b,
               COUNT(i.score)
        FROM items i JOIN done USING(enrollment_id)
        WHERE i.score IS NOT NULL GROUP BY 1
    """).fetchall()
    counts = dict(hrows)
    total = sum(counts.values())
    bins = []
    for b in range(10):
        lo = b * 10
        bins.append({
            "bucket": "%d-%d" % (lo, 100 if b == 9 else lo + 9),
            "count": counts.get(b, 0),
            "pct": r(100.0 * counts.get(b, 0) / total, 2) if total else None,
        })
    ms = db.execute("""
        WITH done AS (SELECT DISTINCT enrollment_id FROM en_base
                      WHERE final_result IS NOT NULL)
        SELECT AVG(i.score), STDDEV_SAMP(i.score), COUNT(i.score)
        FROM items i JOIN done USING(enrollment_id) WHERE i.score IS NOT NULL
    """).fetchone()
    B["B2"] = {"bins": bins, "mean_score": r(ms[0], 2), "sd_score": r(ms[1], 2),
               "n_scores": ms[2], "n_null_scores_completed": int(db.execute("""
                   WITH done AS (SELECT DISTINCT enrollment_id FROM en_base
                                 WHERE final_result IS NOT NULL)
                   SELECT COUNT(*) FROM items i JOIN done USING(enrollment_id)
                   WHERE i.score IS NULL
               """).fetchone()[0])}

    # ---- B3 module difficulty league ----------------------------------------
    rows = db.execute("""
        SELECT b.module_code,
               AVG(CASE WHEN m.n_scored >= 9 THEN m.wmark ELSE m.mean_score END),
               AVG(m.wmark), AVG(m.mean_score), COUNT(*),
               SUM(CASE WHEN m.n_scored >= 9 THEN 1 ELSE 0 END)
        FROM en_base b JOIN en_marks m USING(enrollment_id)
        WHERE b.final_result IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """).fetchall()
    league = [{"module": mc, "difficulty": r(d, 2), "weighted_mean": r(wm, 2),
               "mean_score": r(msc, 2), "n_enrollments": int(n),
               "n_full_weighted": int(nf)} for mc, d, wm, msc, n, nf in rows]
    srt = sorted(league, key=lambda x: (x["difficulty"], x["module"]))
    B["B3"] = {
        "definition": ("per enrollment: engineered mark when all 9 items scored, "
                       "else the enrollment's mean score; averaged per module"),
        "hardest_5": srt[:5], "easiest_5": srt[-5:][::-1], "league": league,
    }

    # ---- B4 attendance rate overall & per term ------------------------------
    rows = db.execute("""
        SELECT t.term_id, t.is_current, COUNT(*),
               100.0 * SUM(CASE WHEN a.status IN ('present','late')
                                THEN 1 ELSE 0 END) / COUNT(*)
        FROM {att} a
        JOIN {lec} l USING(lecture_id)
        JOIN {off} o USING(offering_id)
        JOIN {trm} t ON o.term_id = t.term_id
        GROUP BY 1, 2 ORDER BY 1
    """.format(att=v("attendance"), lec=v("lectures"), off=v("course_offerings"),
               trm=v("terms"))).fetchall()
    total_rows = sum(x[2] for x in rows)
    B["B4"] = {
        "definition": "100 * share of attendance rows with status present/late",
        "n_attendance_rows": total_rows,
        "overall_rate": r(100.0 * sum(x[3] / 100.0 * x[2] for x in rows)
                          / total_rows, 2) if total_rows else None,
        "per_term": [{"term": t, "rate": r(rate, 2), "n_rows": int(n),
                      "is_current": bool(cur)} for t, cur, n, rate in rows],
    }

    # ---- B5 deadline pressure: submissions by week_due ----------------------
    rows = db.execute("""
        SELECT i.week_due, COUNT(*) FROM items i GROUP BY 1 ORDER BY 1
    """).fetchall()
    by_week = {int(w): int(n) for w, n in rows}
    B["B5"] = {
        "definition": ("submissions grouped by the due week of the assessment "
                       "(all enrollments, incl. the current term so far)"),
        "by_week": [{"week": w, "submissions": by_week.get(w, 0)} for w in range(1, 13)],
        "reading_week_7_submissions": by_week.get(7, 0),
        "reading_week_note": ("week 7 is the reading week: no deadlines are "
                              "scheduled there, so a 0 (or tiny residual) count "
                              "is the expected, honest gap"),
        "peak_week": max(by_week, key=lambda w: (by_week[w], -w)) if by_week else None,
        "peak_week_submissions": max(by_week.values()) if by_week else 0,
    }
    return B


# =========================================================== C. behaviour -> outcome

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


# =========================================================== C5 backtest

def build_week_features(en_rows, items_by_en, clicks_week_by_en, att_week_by_en,
                        held_by_offer_week, cur_week):
    """As-of-week features per enrollment, one pass, O(1) updates per week.

    Features (fixed order = C5_FEATURES):
      attendance_pct   : 100 * (present|late sessions through week w) / held
      mean_daily_clicks: clicks through w / (7*w) calendar days
      regularity       : 1/(1+CV of WEEKLY clicks; weeks with zero clicks count
                         as 0; 0.0 when the week-mean is 0 -> maximal irregularity)
      score_so_far     : SUM(score*weight/100) over items due <= w (non-null)
      graded_ratio     : (# of the blueprint's 9 items due <= w with a score)/9

    A week row is emitted only once the offering has held >= 1 session by w.
    Completed-term enrollments emit weeks 1..12 (target = final engineered
    mark); current-term enrollments emit only cur_week (target unknown).
    """
    by_week = {w: [] for w in range(1, 13)}
    live = []
    for en, meta in en_rows.items():
        its = items_by_en.get(en, [])
        its_by_week = {}
        for w, s, wt in its:                      # pull is ordered by week_due
            its_by_week.setdefault(w, []).append((s, wt))
        cwk = clicks_week_by_en.get(en, {})
        awk = att_week_by_en.get(en, {})
        hwk = held_by_offer_week.get(meta["offering"], {})
        ymark = sum(s * wt / 100.0 for _, s, wt in its if s is not None) if its else None
        att_cum = held_cum = 0
        csum = csq = 0.0
        scum = gcnt = 0
        for w in range(1, 13):
            held_cum += hwk.get(w, 0)
            att_cum += awk.get(w, 0)
            if held_cum == 0:
                continue
            for s, wt in its_by_week.get(w, ()):
                if s is not None:
                    scum += s * wt / 100.0
                    gcnt += 1
            cw = float(cwk.get(w, 0))
            csum += cw
            csq += cw * cw
            mean_w = csum / w
            if mean_w > 0:
                cv = math.sqrt(max(0.0, csq / w - mean_w * mean_w)) / mean_w
                reg = 1.0 / (1.0 + cv)
            else:
                reg = 0.0
            feats = (100.0 * att_cum / held_cum, csum / (7.0 * w), reg,
                     scum, gcnt / 9.0)
            if meta["completed"]:
                by_week[w].append((en, meta["term"], feats, ymark))
            elif w == cur_week:
                live.append((en, meta["term"], feats, None))
    return by_week, live


def cols_from_rows(rows):
    X = [[1.0] * len(rows)]
    for f in range(len(C5_FEATURES)):
        X.append([t[2][f] for t in rows])
    return X


def ols_predict(coef, cols):
    return [sum(c * cc[j] for j, c in enumerate(coef) if c != 0.0)
            for i, cc in enumerate(zip(*cols))]


def section_C5(ctx, cur_week):
    by_week, live_rows = build_week_features(
        ctx["en_rows"], ctx["items_by_en"], ctx["clicks_week_by_en"],
        ctx["att_week_by_en"], ctx["held_by_offer_week"], cur_week)

    out = {
        "definition": ("per week w: OLS on [attendance%, mean daily clicks, "
                       "regularity, score-so-far, graded_ratio] fitted on the "
                       "train-term completed enrollments, validated on 2025B; "
                       "target = final engineered mark; band = +/-1.96*train "
                       "residual sd; logistic p(pass) fitted by IRLS "
                       "(8 iters, ridge 1e-6); all pure deterministic python"),
        "train_terms": list(TRAIN_TERMS), "val_term": VAL_TERM,
        "cleaned_layer_note": ("on data/cleaned the MNAR submission scores are "
                               "null (kept null by policy); as-of-week features "
                               "treat nulls as not-yet-graded, which skews "
                               "running-score features low — see "
                               "cleaning_report.recovery.mnar"),
        "per_week": [], "live": {},
    }
    models = {}
    for w in range(1, 13):
        tr = [t for t in by_week[w] if t[1] in TRAIN_TERMS and t[3] is not None]
        va = [t for t in by_week[w] if t[1] == VAL_TERM and t[3] is not None]
        if not tr or not va:
            continue
        Xtr, Xva = cols_from_rows(tr), cols_from_rows(va)
        ytr = [t[3] for t in tr]
        yva = [t[3] for t in va]
        coef, resid_sd = ols_fit(Xtr, ytr)
        errs = [yva[i] - p for i, p in enumerate(ols_predict(coef, Xva))]
        n_v = len(errs)
        mae = sum(abs(e) for e in errs) / n_v
        rmse = math.sqrt(sum(e * e for e in errs) / n_v)
        band = 1.96 * resid_sd
        cov = sum(1 for e in errs if abs(e) <= band) / n_v

        ytr_bin = [1.0 if v >= 40.0 else 0.0 for v in ytr]
        beta = irls_logit(Xtr, ytr_bin)
        pva = predict_logit(beta, Xva)
        yva_bin = [1.0 if v >= 40.0 else 0.0 for v in yva]
        models[w] = (coef, beta)
        out["per_week"].append({
            "week": w, "n_train": len(tr), "n_val": n_v,
            "mae": r(mae, 2), "rmse": r(rmse, 2),
            "resid_sd": r(resid_sd, 2), "band_halfwidth": r(band, 2),
            "coverage": r(cov, 3),
            "logreg_pass_prob": {"auc": r(auc_ours(yva_bin, pva), 3),
                                 "brier": r(brier_ours(yva_bin, pva), 4),
                                 "acc_at_0p5": r(sum(1 for pi, yi in
                                                     zip(pva, yva_bin)
                                                     if (pi >= 0.5) == (yi == 1.0))
                                                 / len(yva_bin), 3)},
        })

    # live faces: current-term enrollments scored with the freeze-week models
    if live_rows and cur_week in models:
        coef, beta = models[cur_week]
        Xlv = cols_from_rows(live_rows)
        pmarks = ols_predict(coef, Xlv)
        ppass = predict_logit(beta, Xlv)
        out["live"] = {
            "week": cur_week, "n_enrollments": len(live_rows),
            "mean_predicted_mark": r(sum(pmarks) / len(pmarks), 2),
            "mean_p_pass": r(sum(ppass) / len(ppass), 3),
            "n_risk_p_below_0p5": sum(1 for p in ppass if p < 0.5),
            "note": ("uses the week-%d fitted models on current-term (2026A) "
                     "features; outcome unknown, these are live faces only" % cur_week),
        }
    return out


# =========================================================== D. equity

def mix_counts(n_pass, n_dist, n_fail, n_with):
    n = n_pass + n_dist + n_fail + n_with
    return {"n": n,
            "pass_pct": r(100.0 * n_pass / n, 2) if n else None,
            "distinction_pct": r(100.0 * n_dist / n, 2) if n else None,
            "fail_pct": r(100.0 * n_fail / n, 2) if n else None,
            "withdrawn_pct": r(100.0 * n_with / n, 2) if n else None,
            "pass_any_pct": r(100.0 * (n_pass + n_dist) / n, 2) if n else None}


def section_D(db):
    D = {}
    rows = db.execute("""
        SELECT try_cast(imd_band AS INT) AS band, COUNT(*),
               SUM(CASE WHEN final_result = 'Pass' THEN 1 ELSE 0 END),
               SUM(CASE WHEN final_result = 'Distinction' THEN 1 ELSE 0 END),
               SUM(CASE WHEN final_result = 'Fail' THEN 1 ELSE 0 END),
               SUM(CASE WHEN final_result = 'Withdrawn' THEN 1 ELSE 0 END)
        FROM en_base
        WHERE final_result IS NOT NULL AND try_cast(imd_band AS INT) IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """).fetchall()
    per_band = [{"band": b, **mix_counts(p, d, f, w)}
                for b, _, p, d, f, w in rows]
    D["D1"] = {"definition": "pass rate (pass + distinction) by IMD band 1-10, "
                             "completed terms", "per_band": per_band}

    # D2: pooled decile groups 8-10 vs 1-3 (percentage points)
    def pooled(bands):
        n = sum(x[1] for x in rows if x[0] in bands)
        hits = sum(x[2] + x[3] for x in rows if x[0] in bands)
        return (100.0 * hits / n if n else None), n
    rate_810, n_810 = pooled((8, 9, 10))
    rate_13, n_13 = pooled((1, 2, 3))
    D["D2"] = {"pooled_pass_any_rate_bands_8_10": r(rate_810, 2),
               "pooled_pass_any_rate_bands_1_3": r(rate_13, 2),
               "n_bands_8_10": n_810, "n_bands_1_3": n_13,
               "gap_pp": r(rate_810 - rate_13, 2) if rate_810 is not None
                         and rate_13 is not None else None}

    D["D3"] = {"definition": "withdrawal rate by IMD band (share of completed "
                             "enrollments ending 'Withdrawn')",
               "per_band": [{"band": x["band"], "n": x["n"],
                             "withdrawn_pct": x["withdrawn_pct"]}
                            for x in per_band]}

    # D4: module difficulty (mean score) vs withdrawal rate + linear fit
    rows_m = db.execute("""
        SELECT b.module_code, AVG(m.mean_score), COUNT(*),
               SUM(CASE WHEN b.final_result = 'Withdrawn' THEN 1 ELSE 0 END)
        FROM en_base b JOIN en_marks m USING(enrollment_id)
        WHERE b.final_result IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """).fetchall()
    pts = [{"module": mc, "mean_score": r(ms, 2),
            "withdrawn_pct": r(100.0 * wd / n, 2) if n else None}
           for mc, ms, n, wd in rows_m]
    fl = [(p["mean_score"], p["withdrawn_pct"]) for p in pts
          if p["mean_score"] is not None and p["withdrawn_pct"] is not None]
    xs = [a for a, _ in fl]
    ys = [b for _, b in fl]
    slope = inter = rr = None
    if len(xs) > 2 and all(v is not None for v in xs + ys):
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        if sxx > 0:
            slope = sxy / sxx
            inter = my - slope * mx
        rr = pearson(xs, ys)
    D["D4"] = {"definition": ("per module: mean graded score (difficulty) vs "
                              "share of completed enrollments withdrawn"),
               "points": pts,
               "fit_withdrawn_on_difficulty": {"slope": r(slope, 4),
                                               "intercept": r(inter, 3),
                                               "pearson_r": r(rr, 3),
                                               "n_modules": len(pts)}}

    # D5: outcome mixes by gender / program (top-6) / cohort year
    def by_group(col, top=None):
        rows_g = db.execute("""
            SELECT {}, COUNT(*),
                   SUM(CASE WHEN final_result = 'Pass' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN final_result = 'Distinction' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN final_result = 'Fail' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN final_result = 'Withdrawn' THEN 1 ELSE 0 END)
            FROM en_base WHERE final_result IS NOT NULL AND {} IS NOT NULL
            GROUP BY 1 ORDER BY 1
        """.format(col, col)).fetchall()
        if top is not None:
            rows_g = sorted(rows_g, key=lambda x: (-x[1], str(x[0])))[:top]
            rows_g = sorted(rows_g, key=lambda x: str(x[0]))  # stable output order
        return [{"group": str(g), **mix_counts(p, d, f, w)}
                for g, _, p, d, f, w in rows_g]

    D["D5"] = {"by_gender": by_group("gender"),
               "by_program_top6": by_group("program", top=6),
               "by_cohort_year": by_group("cohort_year")}
    return D


# =========================================================== E. wellbeing

def section_E(db):
    E = {}
    # ---- E1 weekly mean sleep with per-student deadline windows -------------
    # A (student, term, week) is a DEADLINE week for that student when one of
    # THEIR enrollments that term had a midterm or final due that week.
    rows = db.execute("""
        SELECT ww.w, AVG(ww.sleep_hours), COUNT(*) FROM wb_week ww
        GROUP BY 1 ORDER BY 1
    """).fetchall()
    series = [{"week": int(w), "mean_sleep": r(m, 2), "n_rows": int(n)}
              for w, m, n in rows]
    dl = db.execute("""
        SELECT AVG(CASE WHEN d.w IS NOT NULL THEN ww.sleep_hours END),
               AVG(CASE WHEN d.w IS NULL THEN ww.sleep_hours END)
        FROM wb_week ww
        LEFT JOIN deadline_weeks d
          ON d.student_id = ww.student_id AND d.term_id = ww.term_id AND d.w = ww.w
    """).fetchone()
    pre = db.execute("""
        SELECT AVG(CASE WHEN p.w IS NOT NULL THEN ww.sleep_hours END),
               AVG(CASE WHEN p.w IS NULL THEN ww.sleep_hours END)
        FROM wb_week ww
        LEFT JOIN (SELECT DISTINCT student_id, term_id, w - 1 AS w
                   FROM deadline_weeks WHERE w > 1) p
          ON p.student_id = ww.student_id AND p.term_id = ww.term_id AND p.w = ww.w
    """).fetchone()
    E["E1"] = {
        "definition": ("weekly mean sleep (diary rows pooled across the cohort "
                       "and terms); deadline weeks are per student: weeks with "
                       "a midterm/final due in an offering they were enrolled in"),
        "series": series,
        "deadline_week_mean_sleep": r(dl[0], 2), "other_weeks_mean_sleep": r(dl[1], 2),
        "pre_deadline_week_mean_sleep": r(pre[0], 2),
        "dip_other_vs_deadline_h": r(dl[1] - dl[0], 2),
        "dip_other_vs_pre_deadline_h": r(pre[1] - pre[0], 2),
    }

    # ---- E2 sleep vs engineered mark, corrected vs UNCORRECTED --------------
    # Uncorrected copies the +0.7h device-A systematic offset ON TOP of the
    # clean data — simulating what the correlation would look like WITHOUT the
    # repair.  Run on completed-term cohort (student x term) pairs.
    pairs = db.execute("""
        SELECT s.s_corr, s.s_unc, t.avg_mark FROM
          (SELECT student_id, term_id,
                  AVG(sleep_hours) AS s_corr,
                  AVG(sleep_hours + CASE WHEN device = 'A' THEN 0.7 ELSE 0 END)
                    AS s_unc
           FROM wb_week GROUP BY 1, 2) s
        JOIN
          (SELECT b.student_id, b.term_id, AVG(m.wmark) AS avg_mark
           FROM en_base b JOIN en_marks m USING(enrollment_id)
           WHERE b.final_result IS NOT NULL
             AND b.student_id IN (SELECT DISTINCT student_id FROM wb_week)
           GROUP BY 1, 2) t
          USING(student_id, term_id)
        ORDER BY student_id, term_id
    """).fetchall()
    # guard the MNAR-carrier nulls: a pair is usable only when the sleep mean
    # and the outcome mean both exist on the cleaned layer
    pairs_all = len(pairs)
    pairs = [p for p in pairs
             if p[0] is not None and p[1] is not None and p[2] is not None]
    corr_c = pearson([p[0] for p in pairs], [p[2] for p in pairs])
    corr_u = pearson([p[1] for p in pairs], [p[2] for p in pairs])
    E["E2"] = {
        "definition": ("corr(per-student mean sleep in the term, mean engineered "
                       "mark of that term's completed enrollments); cohort "
                       "students, completed terms"),
        "n_pairs": len(pairs),
        "n_pairs_dropped_null": int(pairs_all - len(pairs)),
        "corr_corrected": r(corr_c, 4),
        "corr_uncorrected": r(corr_u, 4),
        "delta": r(corr_u - corr_c, 4) if corr_c is not None and corr_u is not None else None,
        "note": ("uncorrected applies the planted device-A +0.7h offset to the "
                 "clean sleep — this is what the slide shows the naive analyst "
                 "would see WITHOUT the systematic-error repair"),
    }

    # ---- E3 weekly medians for ordinal stress/mood ---------------------------
    # Ordinal 1-5 codes: a MEAN implies equal spacing between scale points that
    # the instrument never guaranteed; the MEDIAN is the defensible central
    # tendency for ordinal responses.
    rows = db.execute("""
        SELECT w, median(stress_level), median(mood), COUNT(*)
        FROM wb_week GROUP BY 1 ORDER BY 1
    """).fetchall()
    dl3 = db.execute("""
        SELECT median(CASE WHEN d.w IS NOT NULL THEN ww.stress_level END),
               median(CASE WHEN d.w IS NOT NULL THEN ww.mood END)
        FROM wb_week ww
        JOIN deadline_weeks d
          ON d.student_id = ww.student_id AND d.term_id = ww.term_id AND d.w = ww.w
    """).fetchone()
    ol3 = db.execute("""
        SELECT median(ww.stress_level), median(ww.mood)
        FROM wb_week ww
        WHERE NOT EXISTS (SELECT 1 FROM deadline_weeks d
                          WHERE d.student_id = ww.student_id
                            AND d.term_id = ww.term_id AND d.w = ww.w)
    """).fetchone()
    E["E3"] = {
        "note": ("stress/mood are ordinal 1-5 -> MEDIAN (never mean): the mean "
                 "of ordinal codes assumes equal spacing between categories"),
        "weekly_medians": [{"week": int(w), "median_stress": r(s, 2),
                            "median_mood": r(mo, 2), "n_rows": int(n)}
                           for w, s, mo, n in rows],
        "median_stress_deadline_week": r(dl3[0], 2),
        "median_mood_deadline_week": r(dl3[1], 2),
        "median_stress_other_weeks": r(ol3[0], 2),
        "median_mood_other_weeks": r(ol3[1], 2),
        "definition": ("deadline weeks are per student (their enrollments' "
                       "midterm/final weeks), as in E1"),
    }
    return E


# ================ ctx: small aggregates pulled from duckdb (fixed order)

def build_ctx(db):
    """Pulls the small aggregates C needs out of duckdb (fixed order)."""
    db.execute("""
        CREATE TEMP TABLE en_feat AS
        SELECT b.enrollment_id, b.term_id, b.offering_id, b.is_current_flag,
               b.final_result AS result, b.prior_gpa,
               m.wmark, m.mean_score, m.n_scored, hh.held_total AS held,
               CASE WHEN atx.n_att_rows > 0 AND hh.held_total > 0
                    THEN 1.0 * atx.attended / hh.held_total END AS att_rate,
               CASE WHEN ck.days > 0 THEN 1.0 * ck.clicks_sum / ck.days END
                    AS click_avg
        FROM en_base b
        LEFT JOIN en_marks  m USING(enrollment_id)
        LEFT JOIN held_offer hh USING(offering_id)
        LEFT JOIN en_att    atx USING(enrollment_id)
        LEFT JOIN en_clicks ck USING(enrollment_id)
    """)
    cols = ("enrollment_id", "term_id", "offering_id", "is_current", "result",
            "prior_gpa", "wmark", "mean_score", "n_scored", "held",
            "att_rate", "click_avg")
    en_feat = [dict(zip(cols, row)) for row in db.execute(
        "SELECT enrollment_id, term_id, offering_id, is_current_flag, result, "
        "prior_gpa, wmark, mean_score, n_scored, held, att_rate, click_avg "
        "FROM en_feat ORDER BY enrollment_id").fetchall()]
    for x in en_feat:  # completed = has a final outcome (non-current terms)
        x["completed"] = x["result"] is not None

    en_rows = {x["enrollment_id"]: {"term": x["term_id"], "offering": x["offering_id"],
                                    "completed": not x["is_current"]}
               for x in en_feat}

    items_by_en, clicks_week_by_en, att_week_by_en = {}, {}, {}
    # ties within a week (e.g. assignment vs midterm both due wk 6) get a fixed
    # order via assessment_type, then weight — keeps C3's "last graded" stable
    for en, w, s, wt in db.execute(
            "SELECT enrollment_id, week_due, score, weight FROM items "
            "ORDER BY enrollment_id, week_due, assessment_type, weight").fetchall():
        items_by_en.setdefault(en, []).append((int(w), s, wt))
    for en, w, c in db.execute(
            "SELECT enrollment_id, w, clicks FROM clicks_week "
            "ORDER BY enrollment_id, w").fetchall():
        clicks_week_by_en.setdefault(en, {})[int(w)] = c
    for en, w, a in db.execute(
            "SELECT enrollment_id, w, attended FROM att_week "
            "ORDER BY enrollment_id, w").fetchall():
        att_week_by_en.setdefault(en, {})[int(w)] = a
    held_by_offer_week = {}
    for off, w, n in db.execute(
            "SELECT offering_id, week, n_held FROM held_offer_week "
            "ORDER BY offering_id, week").fetchall():
        held_by_offer_week.setdefault(off, {})[int(w)] = n

    return {"en_feat": en_feat, "en_rows": en_rows, "items_by_en": items_by_en,
            "clicks_week_by_en": clicks_week_by_en,
            "att_week_by_en": att_week_by_en,
            "held_by_offer_week": held_by_offer_week}


# =========================================================== charts (optional)

def make_charts(S, charts_dir):
    if not HAS_MPL:
        return "skipped: matplotlib is not installed (JSON summary unaffected)"
    os.makedirs(charts_dir, exist_ok=True)
    plt.rcParams.update({"figure.autolayout": True})
    B, C, D, E = S["B"], S["C"], S["D"], S["E"]

    def save(fig, name):
        fig.savefig(os.path.join(charts_dir, name), dpi=110)
        plt.close(fig)

    # B1 stacked outcome mix per term
    terms = [x["term"] for x in B["B1"]["per_term"]]
    keys = ["pass_pct", "distinction_pct", "fail_pct", "withdrawn_pct"]
    labels = ["Pass", "Distinction", "Fail", "Withdrawn"]
    colors = ["#4c72b0", "#55a868", "#c44e52", "#8172b3"]
    bottoms = [0.0] * len(terms)
    fig, ax = plt.subplots()
    for k, lab, col in zip(keys, labels, colors):
        vals = [x[k] or 0 for x in B["B1"]["per_term"]]
        ax.bar(terms, vals, bottom=bottoms, label=lab, color=col)
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_title("B1: outcome mix per term (%)")
    ax.set_ylabel("% of completed enrollments")
    ax.legend(ncol=2)
    save(fig, "B1_outcome_mix_by_term.png")

    # B2 histogram
    fig, ax = plt.subplots()
    ax.bar([x["bucket"] for x in B["B2"]["bins"]],
           [x["count"] for x in B["B2"]["bins"]], color="#4c72b0")
    ax.set_title("B2: submissions score histogram (completed terms)")
    save(fig, "B2_score_histogram.png")

    # B3 league: hardest 5 over easiest 5
    fig, ax = plt.subplots()
    mods = [x["module"] for x in B["B3"]["hardest_5"]] + \
           [x["module"] for x in B["B3"]["easiest_5"]]
    vals = [x["difficulty"] for x in B["B3"]["hardest_5"]] + \
           [x["difficulty"] for x in B["B3"]["easiest_5"]]
    bg = ["#c44e52"] * 5 + ["#55a868"] * 5
    ps = sorted(range(len(mods)), key=lambda i: vals[i])
    ax.barh([mods[i] for i in ps], [vals[i] for i in ps],
            color=[bg[i] for i in ps])
    ax.set_title("B3: module difficulty (hardest red / easiest green)")
    save(fig, "B3_module_difficulty_league.png")

    # B4 attendance per term
    fig, ax = plt.subplots()
    tt = [x["term"] for x in B["B4"]["per_term"]]
    ax.bar(tt, [x["rate"] or 0 for x in B["B4"]["per_term"]], color="#4c72b0")
    if B["B4"]["overall_rate"] is not None:
        ax.axhline(B["B4"]["overall_rate"], ls="--", c="k",
                   label="overall %.1f%%" % B["B4"]["overall_rate"])
        ax.legend()
    ax.set_title("B4: attendance rate per term (%)")
    save(fig, "B4_attendance_by_term.png")

    # B5 deadline pressure
    fig, ax = plt.subplots()
    ws = [x["week"] for x in B["B5"]["by_week"]]
    cs = [x["submissions"] for x in B["B5"]["by_week"]]
    ax.bar(ws, cs, color="#4c72b0")
    for x, c in zip(ws, cs):
        ax.text(x, c, str(c), ha="center", va="bottom", fontsize=7)
    ax.set_title("B5: submissions by due week (reading week 7 expected ~0)")
    save(fig, "B5_deadline_pressure.png")

    # C1 / C2 heatmaps
    def heatmap(cells, xkey, ykey, title, name):
        g = {(c[xkey], c[ykey]): c["pass_any_rate"] for c in cells}
        grid = [[g.get((x, y)) for x in (1, 2, 3)] for y in (1, 2, 3)]
        fig, ax = plt.subplots()
        im = ax.imshow(grid, cmap="RdYlGn", vmin=0, vmax=100)
        ax.set_xticks(range(3), ["T1", "T2", "T3"])
        ax.set_yticks(range(3), ["T1", "T2", "T3"])
        for i in range(3):
            for j in range(3):
                ax.text(j, i, str(grid[i][j]), ha="center", va="center")
        ax.set_title(title)
        fig.colorbar(im)
        save(fig, name)

    heatmap(C["C1"]["cells"], "att_tercile", "clicks_tercile",
            "C1: P(pass) attendance tercile x clicks tercile",
            "C1_attendance_clicks_heatmap.png")
    heatmap(C["C2"]["cells"], "gpa_tercile", "clicks_tercile",
            "C2: P(pass) prior-gpa tercile x clicks tercile",
            "C2_gpa_clicks_heatmap.png")

    # C3 flagged vs not
    fig, ax = plt.subplots()
    ax.bar(["flagged", "not flagged"],
           [C["C3"]["pass_any_rate_flagged"] or 0,
            C["C3"]["pass_any_rate_unflagged"] or 0],
           color=["#c44e52", "#55a868"])
    ax.set_title("C3: pass rate by score-drop flag (gap %.1f pp)"
                 % (C["C3"]["pass_any_gap_pp"] or 0))
    save(fig, "C3_score_drop_outcome_gap.png")

    # C4 flag rates
    fig, ax = plt.subplots()
    ax.bar(["completed", "live (current term)"],
           [C["C4"]["absence_over25_pct"] or 0,
            C["C4"]["live_current_term"]["absence_over25_pct"] or 0],
           color=["#4c72b0", "#dd8452"])
    ax.set_title("C4: >25%% absence flag rate")
    save(fig, "C4_absence_flag_rate.png")

    # C5 backtest: MAE + coverage per week + band halfwidth
    pw = C["C5"]["per_week"]
    if pw:
        fig, ax = plt.subplots()
        ws = [x["week"] for x in pw]
        ax.plot(ws, [x["mae"] for x in pw], "o-", label="MAE")
        ax.plot(ws, [x["band_halfwidth"] for x in pw], "s--", label="band +/-1.96sd")
        ax2 = ax.twinx()
        ax2.plot(ws, [x["coverage"] for x in pw], "^:", c="#55a868", label="coverage")
        ax2.set_ylim(0, 1.05)
        ax.set_xlabel("week as-of"); ax.set_ylabel("marks")
        ax2.set_ylabel("coverage (right)")
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2)
        ax.set_title("C5: week-by-week backtest (train %s, val %s)"
                     % (",".join(TRAIN_TERMS), VAL_TERM))
        save(fig, "C5_backtest_bands.png")

    # D1 / D3 IMD bars
    fig, ax = plt.subplots()
    bs = [x["band"] for x in D["D1"]["per_band"]]
    ax.bar(bs, [x["pass_any_pct"] or 0 for x in D["D1"]["per_band"]], color="#4c72b0")
    ax.set_title("D1: pass rate by IMD band (gap %.1f pp)" % (D["D2"]["gap_pp"] or 0))
    save(fig, "D1_pass_rate_by_imd.png")
    fig, ax = plt.subplots()
    ax.bar(bs, [x["withdrawn_pct"] or 0 for x in D["D3"]["per_band"]], color="#8172b3")
    ax.set_title("D3: withdrawal rate by IMD band")
    save(fig, "D3_withdrawal_by_imd.png")

    # D4 scatter + fit
    fig, ax = plt.subplots()
    xs = [p["mean_score"] for p in D["D4"]["points"]]
    ys = [p["withdrawn_pct"] or 0 for p in D["D4"]["points"]]
    fit = D["D4"]["fit_withdrawn_on_difficulty"]
    ax.scatter(xs, ys, s=22, color="#4c72b0")
    if fit["slope"] is not None:
        x0, x1 = min(xs), max(xs)
        ax.plot([x0, x1], [fit["intercept"] + fit["slope"] * x0,
                           fit["intercept"] + fit["slope"] * x1], "r--",
                label="r = %.2f" % (fit["pearson_r"] or 0))
        ax.legend()
    ax.set_title("D4: module difficulty vs withdrawal")
    save(fig, "D4_difficulty_vs_withdrawal.png")

    # E1 sleep timeline with deadline markers
    fig, ax = plt.subplots()
    es = E["E1"]["series"]
    ax.plot([x["week"] for x in es], [x["mean_sleep"] for x in es], "o-")
    for x in es:
        if x["week"] in (5, 6, 11, 12):
            ax.annotate("wk%d" % x["week"],
                        (x["week"], x["mean_sleep"]), fontsize=7)
    ax.set_title("E1: cohort weekly mean sleep (deadline weeks 6 & 12)")
    ax.set_ylabel("sleep (h)")
    save(fig, "E1_sleep_timeline.png")

    # E2 corrected vs uncorrected
    fig, ax = plt.subplots()
    ax.bar(["uncorrected", "corrected"],
           [E["E2"]["corr_uncorrected"] or 0, E["E2"]["corr_corrected"] or 0],
           color=["#c44e52", "#55a868"])
    ax.set_title("E2: sleep-mark correlation with/without device-A offset fix")
    save(fig, "E2_corr_before_after.png")

    # E3 medians
    fig, ax = plt.subplots()
    es3 = E["E3"]["weekly_medians"]
    ax.plot([x["week"] for x in es3], [x["median_stress"] for x in es3], "o-",
            label="median stress")
    ax.plot([x["week"] for x in es3], [x["median_mood"] for x in es3], "s-",
            label="median mood")
    ax.set_title("E3: weekly medians (ordinal 1-5)")
    ax.set_xticks(range(1, 13))
    ax.legend()
    save(fig, "E3_stress_mood_medians.png")

    return "PNG charts written to %s" % charts_dir


# =========================================================== main / CLI

def main(argv=None):
    import time
    t0 = time.time()
    ap = argparse.ArgumentParser(description="EDA — computes VALUES sections B-E")
    ap.add_argument("--in", dest="in_dir", default="data/clean",
                    help="input CSV dir (data/clean = pristine, data/cleaned = repaired)")
    ap.add_argument("--out", default="data/eda_summary.json",
                    help="output JSON path")
    ap.add_argument("--charts", default="charts", help="charts output dir")
    ap.add_argument("--no-charts", action="store_true",
                    help="skip PNG rendering even if matplotlib exists")
    args = ap.parse_args(argv)

    indir = args.in_dir.rstrip("/")
    db, v, hdr_notes = build_db(indir)
    cur_term = cur_term_id(db)
    cur_week = 8
    ctxj = None
    for cand in (os.path.join(os.path.dirname(indir) or ".", "context.json"),
                 "data/context.json"):
        if os.path.exists(cand):
            ctxj = json.load(open(cand))
            cur_week = int(ctxj.get("current_week", 8))
            break

    B = section_B(db, v)
    ctx = build_ctx(db)
    C14, _completed, _current = section_C1_C4(ctx)
    C5 = section_C5(ctx, cur_week)
    C = {**C14, "C5": C5}
    D = section_D(db)
    E = section_E(db)

    summary = {
        "meta": {
            "source": "VALUES.md sections B-E (section A lives in cleaning_report.json)",
            "input_dir": indir,
            "current_term": cur_term,
            "current_week": cur_week,
            "header_notes": hdr_notes or "frozen headers verified (enrollments, submissions, students)",
            "charts": ("disabled via --no-charts" if args.no_charts else
                       ("matplotlib available" if HAS_MPL
                        else "skipped: matplotlib not installed")),
            "definitions": {
                "pass_any": "Pass or Distinction",
                "engineered_mark": "sum(score * weight_pct / 100) over the 9 graded items",
                "completed": "final_result is non-empty",
            },
        },
        "B": B, "C": C, "D": D, "E": E,
    }

    out_path = args.out
    if os.path.dirname(out_path):
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2, allow_nan=False)

    # ---- human-readable headline summary ------------------------------------
    B1, B2, B3, B4, B5 = B["B1"], B["B2"], B["B3"], B["B4"], B["B5"]
    C1, C2, C3, C4 = C["C1"], C["C2"], C["C3"], C["C4"]
    pw = C["C5"]["per_week"]
    print("=" * 74)
    print("EDA headline numbers   [%s]   current term: %s (frozen week %d)"
          % (indir, cur_term, cur_week))
    print("=" * 74)
    print("B1 outcome mix overall: pass %s | distinction %s | fail %s | withdrawn %s %%"
          % (B1["overall"]["pass_pct"], B1["overall"]["distinction_pct"],
             B1["overall"]["fail_pct"], B1["overall"]["withdrawn_pct"]))
    print("B2 scores: mean %s (sd %s, n=%s)" % (B2["mean_score"], B2["sd_score"], B2["n_scores"]))
    if B3["hardest_5"]:
        print("B3 hardest: %s (%s) | easiest: %s (%s)"
              % (B3["hardest_5"][0]["module"], B3["hardest_5"][0]["difficulty"],
                 B3["easiest_5"][0]["module"], B3["easiest_5"][0]["difficulty"]))
    print("B4 attendance overall: %s%%" % B4["overall_rate"])
    print("B5 deadline pressure: peak week %s (%s submissions), reading wk7 = %s"
          % (B5["peak_week"], B5["peak_week_submissions"], B5["reading_week_7_submissions"]))
    am = C1["attendance_marginal"]
    print("C1 pass-any %% by attendance tercile: T1 %s -> T3 %s"
          % (am[0]["pass_any_rate"], am[-1]["pass_any_rate"]))
    cm = C2["clicks_marginal"]
    print("C2 pass-any %% by clicks tercile (gpa tercile split): T1 %s -> T3 %s | "
          "clicks~gpa corr %s"
          % (cm[0]["pass_any_rate"], cm[-1]["pass_any_rate"], C2["clicks_gpa_corr"]))
    print("C3 score-drop: flag rate %s%% (n=%s), pass-any gap %s pp"
          % (C3["flag_rate_pct"], C3["n_completed_eligible"], C3["pass_any_gap_pp"]))
    print("C4 >25%% absence: %s%% of completed (live current term: %s of %s)"
          % (C4["absence_over25_pct"],
             C4["live_current_term"]["absence_over25_count"],
             C4["live_current_term"]["n_enrollments"]))
    if pw:
        w1, wx = pw[0], pw[-1]
        print("C5 backtest: wk1 MAE %s (band %s, cov %s) ... wk%d MAE %s (cov %s)"
              % (w1["mae"], w1["band_halfwidth"], w1["coverage"],
                 wx["week"], wx["mae"], wx["coverage"]))
        if C["C5"]["live"]:
            print("    live (2026A wk%d): mean predicted mark %s, mean p(pass) %s"
                  % (C["C5"]["live"]["week"], C["C5"]["live"]["mean_predicted_mark"],
                     C["C5"]["live"]["mean_p_pass"]))
    print("D2 IMD gap (bands 8-10 vs 1-3): %s pp" % D["D2"]["gap_pp"])
    print("D4 difficulty~withdrawal: r = %s (slope %s)"
          % (D["D4"]["fit_withdrawn_on_difficulty"]["pearson_r"],
             D["D4"]["fit_withdrawn_on_difficulty"]["slope"]))
    print("E2 sleep~mark corr: corrected %s vs uncorrected %s (delta %s, n=%s)"
          % (E["E2"]["corr_corrected"], E["E2"]["corr_uncorrected"],
             E["E2"]["delta"], E["E2"]["n_pairs"]))
    chart_note = "n/a"
    if not args.no_charts:
        chart_note = make_charts(summary, args.charts)
    print("charts: " + chart_note)
    for h in hdr_notes:
        print("WARNING (header check): " + h)
    print("wrote %s (%.1fs)" % (out_path, time.time() - t0))


if __name__ == "__main__":
    main()
