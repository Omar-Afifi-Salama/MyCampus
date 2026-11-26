"""eda.univariate — Phase 3 section U: per-table descriptive statistics.

Measurement-level driven (the plan's rule set): nominal -> counts/percentages,
ordinal -> median/IQR/mode/frequencies, ratio -> mean+SD and median+IQR with
skewness.  Section U also carries the MNAR integrity analysis for
submissions.score: missingness by group, the inflation of the observed mean
against the pristine answer key, and the missingness staircase by true score.
"""

import os

from .describe import describe_ratio, describe_ordinal, describe_nominal, hist_bins
from .stats import r

# ---------------------------------------------------------------- section U

def section_U(db, v, truth_dir=None):
    U = {}

    # ---- U1 students -------------------------------------------------------
    rows = db.execute("SELECT gender, COUNT(*) FROM {s} GROUP BY 1"
                      .format(s=v("students"))).fetchall()
    prog = db.execute("SELECT program, COUNT(*) FROM {s} GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 6".format(s=v("students"))).fetchall()
    reg = db.execute("SELECT region, COUNT(*) FROM {s} GROUP BY 1 ORDER BY 2 DESC, 1".format(s=v("students"))).fetchall()
    res = db.execute("SELECT campus_resident, COUNT(*) FROM {s} GROUP BY 1".format(s=v("students"))).fetchall()
    bands = [x[0] for x in db.execute(
        "SELECT try_cast(imd_band AS INT) FROM {s} WHERE imd_band IS NOT NULL"
        .format(s=v("students"))).fetchall()]
    ratios = db.execute("""
        SELECT try_cast(prior_gpa AS DOUBLE), try_cast(commute_minutes AS DOUBLE)
        FROM {s}
    """.format(s=v("students"))).fetchall()
    U["U1"] = {
        "definition": "descriptives for the 2,000-student roster",
        "gender": describe_nominal(rows),
        "program_top6": describe_nominal(prog),
        "region": describe_nominal(reg),
        "campus_resident": describe_nominal(res),
        "imd_band": describe_ordinal(bands, levels=list(range(1, 11))),
        "prior_gpa": describe_ratio([x[0] for x in ratios]),
        "prior_gpa_bins": hist_bins([x[0] for x in ratios]),
        "commute_minutes": describe_ratio([x[1] for x in ratios], unit="min"),
        "commute_bins": hist_bins([x[1] for x in ratios]),
    }

    # ---- U2 enrollments -----------------------------------------------------
    rows = db.execute("""
        SELECT t.term_id, t.is_current, e.final_result, COUNT(*)
        FROM {e} e JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        GROUP BY 1, 2, 3 ORDER BY 1, 3
    """.format(e=v("enrollments"), o=v("course_offerings"), t=v("terms"))).fetchall()
    res_all = {}
    per_term = {}
    for term, cur, res, n in rows:
        res_all[res if res is not None else "(active 2026A)"] = \
            res_all.get(res if res is not None else "(active 2026A)", 0) + n
        per_term.setdefault(term, {})[res if res is not None else "active"] = n
    U["U2"] = {
        "definition": ("enrollment counts: final_result frequencies over all "
                       "terms (blank result = the live 2026A snapshot)"),
        "final_result": describe_nominal(sorted(res_all.items())),
        "per_term": [{"term": t,
                      "active": per_term[t].get("active", 0),
                      "pass": per_term[t].get("Pass", 0),
                      "distinction": per_term[t].get("Distinction", 0),
                      "fail": per_term[t].get("Fail", 0),
                      "withdrawn": per_term[t].get("Withdrawn", 0)}
                     for t in sorted(per_term)],
    }

    # ---- U3 attendance ------------------------------------------------------
    rows = db.execute("""
        SELECT t.is_current, a.status, COUNT(*)
        FROM {a} a JOIN {l} l USING(lecture_id)
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        GROUP BY 1, 2 ORDER BY 2
    """.format(a=v("attendance"), l=v("lectures"), o=v("course_offerings"),
               t=v("terms"))).fetchall()
    U["U3"] = {
        "definition": ("attendance status frequencies; completed terms and "
                       "the live 2026A snapshot are reported separately"),
        "completed_terms": describe_nominal([(s, c) for cur, s, c in rows
                                             if not cur]),
        "current_term_live": describe_nominal([(s, c) for cur, s, c in rows
                                               if cur]),
    }

    # ---- U4 submissions + MNAR integrity ------------------------------------
    rows = db.execute("""
        SELECT t.is_current, try_cast(x.score AS DOUBLE)
        FROM {x} x
        JOIN {a} a USING(assessment_id)
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
    """.format(x=v("submissions"), a=v("assessments"), o=v("course_offerings"),
               t=v("terms"))).fetchall()
    obs_completed = [s for cur, s in rows if not cur and s is not None]
    obs_all = [s for _, s in rows if s is not None]
    miss_all = sum(1 for _, s in rows if s is None)
    miss_completed = sum(1 for cur, s in rows if not cur and s is None)
    n_all = len(rows)
    # missingness by group (share of rows with a NULL score)
    miss_by_term = db.execute("""
        SELECT t.term_id, t.is_current, COUNT(*),
               SUM(CASE WHEN try_cast(x.score AS DOUBLE) IS NULL THEN 1 ELSE 0 END)
        FROM {x} x JOIN {a} a USING(assessment_id)
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        GROUP BY 1, 2 ORDER BY 1
    """.format(x=v("submissions"), a=v("assessments"),
               o=v("course_offerings"), t=v("terms"))).fetchall()
    miss_by_type = db.execute("""
        SELECT a.assessment_type, COUNT(*),
               SUM(CASE WHEN try_cast(x.score AS DOUBLE) IS NULL THEN 1 ELSE 0 END)
        FROM {x} x JOIN {a} a USING(assessment_id)
        GROUP BY 1 ORDER BY 1
    """.format(x=v("submissions"), a=v("assessments"))).fetchall()
    miss_by_module = db.execute("""
        SELECT m.module_code, COUNT(*),
               SUM(CASE WHEN try_cast(x.score AS DOUBLE) IS NULL THEN 1 ELSE 0 END)
        FROM {x} x JOIN {a} a USING(assessment_id)
        JOIN {o} o USING(offering_id)
        JOIN {m} m USING(module_code)
        GROUP BY 1 HAVING COUNT(*) >= 1000 ORDER BY 1
    """.format(x=v("submissions"), a=v("assessments"),
               o=v("course_offerings"), m=v("modules"))).fetchall()
    miss_by_cohort = db.execute("""
        SELECT try_cast(s2.cohort_year AS INT), COUNT(*),
               SUM(CASE WHEN try_cast(x.score AS DOUBLE) IS NULL THEN 1 ELSE 0 END)
        FROM {x} x JOIN {a} a USING(assessment_id)
        JOIN {s2} s2 ON s2.student_id = x.student_id
        GROUP BY 1 ORDER BY 1
    """.format(x=v("submissions"), a=v("assessments"), s2=v("students"))).fetchall()

    def mr(rows_mr):
        # rows come as (group..., n, missing): group = first col, counts last two
        return [{"group": str(row[0]), "n": int(row[-2]), "missing": int(row[-1]),
                 "missing_pct": r(100.0 * row[-1] / row[-2], 2) if row[-2] else None}
                for row in rows_mr]

    truth_block = None
    if truth_dir and os.path.exists(os.path.join(truth_dir, "submissions.csv")):
        tro = db.execute("""
            SELECT COUNT(*), SUM(CASE WHEN try_cast(score AS DOUBLE) IS NULL
                                      THEN 1 ELSE 0 END),
                   AVG(try_cast(score AS DOUBLE))
            FROM read_csv_auto('%s', header=true)
        """ % os.path.join(truth_dir, "submissions.csv")).fetchone()
        truth_n, _, truth_mean = int(tro[0]), int(tro[1]), tro[2]
        # MNAR signature: missingness in the cleaned layer, bucketed by the
        # TRUE score from the pristine layer (same submission_id).  If the
        # missingness depended only on other columns (MAR), every bucket
        # would show the same rate; the rising staircase IS the MNAR proof.
        sig = db.execute(("""
            WITH t AS (
                SELECT submission_id, try_cast(score AS DOUBLE) AS tscore
                FROM read_csv_auto('%s', header=true)
                WHERE try_cast(score AS DOUBLE) IS NOT NULL)
            SELECT CASE WHEN tscore < 40 THEN '0-39'
                        WHEN tscore < 60 THEN '40-59'
                        WHEN tscore < 80 THEN '60-79'
                        ELSE '80-100' END AS band,
                    COUNT(*),
                    SUM(CASE WHEN try_cast(c.score AS DOUBLE) IS NULL
                             THEN 1 ELSE 0 END)
            FROM {x} c JOIN t USING(submission_id)
            GROUP BY 1 ORDER BY 1
        """ % os.path.join(truth_dir, "submissions.csv")
        ).format(x=v("submissions"))).fetchall()
        truth_block = {
            "truth_dir": truth_dir,
            "note": ("the pristine directory holds the full-data scores (no "
                     "MNAR holes) — comparing it with the cleaned layer "
                     "measures exactly what the missingness did"),
            "truth_n_scores": truth_n,
            "truth_mean": r(truth_mean, 2),
            "observed_n_scores": len(obs_all),
            "observed_mean": r(sum(obs_all) / len(obs_all), 2) if obs_all else None,
            "inflation_points": (r(sum(obs_all) / len(obs_all) - truth_mean, 2)
                                 if obs_all and truth_mean is not None else None),
            "missing_pct_by_truth_score_band": [
                {"truth_score_band": row[0], "n": int(row[1]),
                 "missing": int(row[2]),
                 "missing_pct": r(100.0 * row[2] / row[1], 2) if row[1] else None}
                for row in sig],
            "signature_note": ("the staircase (low-true-score buckets missing "
                               "far more often) is the fingerprint of MNAR: "
                               "the missingness depends on the value itself, "
                               "which is exactly why filling is forbidden"),
        }
    U["U4"] = {
        "definition": ("submissions.score on the cleaned layer: observed "
                       "score descriptives + the MNAR missingness structure; "
                       "missing scores are NEVER imputed (policy)"),
        "observed_completed_terms": describe_ratio(obs_completed),
        "observed_all_terms": describe_ratio(obs_all),
        "missing_rows_total": miss_all,
        "missing_rows_completed": miss_completed,
        "missing_pct_all": r(100.0 * miss_all / n_all, 2) if n_all else None,
        "missing_pct_by_term": mr(miss_by_term),
        "missing_pct_by_assessment_type": mr(miss_by_type),
        "missing_pct_by_module_top5": mr(sorted(
            miss_by_module, key=lambda x: (-x[2] / max(x[1], 1), x[0]))[:5]),
        "missing_pct_by_module_bottom5": mr(sorted(
            miss_by_module, key=lambda x: (x[2] / max(x[1], 1), x[0]))[:5]),
        "missing_pct_by_cohort_year": mr(miss_by_cohort),
        "mnar_inflation": truth_block,
        "policy_note": ("any fill (mean/zero) would drag the survivors toward "
                        "the answer key's shape and flatter the course — the "
                        "cleaned layer keeps them NULL by design"),
    }

    # ---- U5 activity --------------------------------------------------------
    act = db.execute("""
        SELECT COUNT(*), AVG(try_cast(clicks AS DOUBLE)),
               median(try_cast(clicks AS DOUBLE)),
               SUM(CASE WHEN try_cast(clicks AS BIGINT) = 0 THEN 1 ELSE 0 END),
               percentile_cont(0.99) WITHIN GROUP (ORDER BY try_cast(clicks AS DOUBLE))
        FROM {a}
    """.format(a=v("activity"))).fetchone()
    U["U5"] = {
        "definition": ("campus-level daily click counts (every logged "
                       "student-offering day); heavy tail -> medians over "
                       "means where it matters"),
        "n_rows": int(act[0]),
        "mean_clicks": r(act[1], 2), "median_clicks": r(act[2], 2),
        "zero_click_days_pct": r(100.0 * act[3] / act[0], 2),
        "p99_clicks": r(act[4], 1),
        "note": ("a 99th percentile far above the median marks the "
                 "bot-burst / deadline-night tail the cleaner flagged"),
    }

    # ---- U6 wellbeing -------------------------------------------------------
    wb = db.execute("""
        SELECT try_cast(sleep_hours AS DOUBLE),
               try_cast(stress_level AS INT),
               try_cast(mood AS INT), try_cast(active_minutes AS DOUBLE),
               device
        FROM {w}
    """.format(w=v("wellbeing"))).fetchall()
    U["U6"] = {
        "definition": ("the 300 opt-in students' daily diary: sleep and "
                       "active minutes as ratio, stress/mood as ordinal, "
                       "device as nominal"),
        "n_students": int(db.execute("SELECT COUNT(DISTINCT student_id) "
                                     "FROM {w}".format(w=v("wellbeing"))).fetchone()[0]),
        "sleep_hours": describe_ratio([x[0] for x in wb], unit="h"),
        "active_minutes": describe_ratio([x[3] for x in wb], unit="min"),
        "stress_level": describe_ordinal([x[1] for x in wb], levels=[1, 2, 3, 4, 5]),
        "mood": describe_ordinal([x[2] for x in wb], levels=[1, 2, 3, 4, 5]),
        "device": describe_nominal([(x[4], 1) for x in wb]),
    }

    # ---- U9 engagement streaks ----------------------------------------------
    # active day = (student, date) with clicks > 0 on ANY offering; a streak is
    # a run of consecutive active days.  Longest run per student, all terms.
    act = db.execute("""
        SELECT student_id, date FROM {a}
        WHERE try_cast(clicks AS BIGINT) > 0
        GROUP BY 1, 2 ORDER BY 1, 2
    """.format(a=v("activity"))).fetchall()
    days = {sid: (lg, ac) for sid, lg, ac in db.execute("""
        SELECT student_id, COUNT(*) AS logged,
               SUM(CASE WHEN try_cast(clicks AS BIGINT) > 0 THEN 1 ELSE 0 END) AS ac
        FROM (SELECT student_id, date, SUM(try_cast(clicks AS BIGINT)) AS clicks
              FROM {a} GROUP BY 1, 2)
        GROUP BY 1 ORDER BY 1
    """.format(a=v("activity"))).fetchall()}
    runs = {}
    cur_s, cur_len, prev = None, 0, None
    from datetime import date as _date
    longest = {}
    for sid, d in act:
        y, m, dd = (int(x) for x in str(d).split("-"))
        d = _date(y, m, dd)
        if sid != cur_s:
            cur_s, cur_len, prev = sid, 1, d
            longest[cur_s] = 1
        else:
            cur_len = cur_len + 1 if (d - prev).days == 1 else 1
            prev = d
            longest[cur_s] = max(longest.get(cur_s, 0), cur_len)
    vals = sorted(longest.values())
    n_s = len(vals)
    band = lambda lo, hi: sum(1 for x in vals if lo <= x <= hi)
    days = {sid: (lg, ac) for sid, lg, ac in db.execute("""
        SELECT student_id, COUNT(*) AS logged,
               SUM(CASE WHEN try_cast(clicks AS BIGINT) > 0 THEN 1 ELSE 0 END) AS ac
        FROM (SELECT student_id, date, SUM(try_cast(clicks AS BIGINT)) AS clicks
              FROM {a} GROUP BY 1, 2)
        GROUP BY 1 ORDER BY 1
    """.format(a=v("activity"))).fetchall()}
    rates = sorted(ac / lg for sid, (lg, ac) in days.items() if lg)
    U["U9"] = {
        "definition": ("engagement streaks: for each student, the longest run "
                       "of consecutive days with any platform activity, across "
                       "all terms, plus the share of logged days that were "
                       "active — in this world the streak measure turns out "
                       "degenerate (see note)"),
        "n_students": n_s,
        "median_longest_streak": (vals[n_s // 2] if n_s else None),
        "p90_longest_streak": (vals[int(0.9 * (n_s - 1))] if n_s else None),
        "max_streak": (vals[-1] if vals else None),
        "share_streak_7plus_pct": (r(100.0 * sum(1 for x in vals if x >= 7)
                                     / n_s, 2) if n_s else None),
        "longest_streak_hist": [
            {"band": b, "count": band(lo, hi)}
            for b, lo, hi in (("1-2", 1, 2), ("3-4", 3, 4), ("5-6", 5, 6),
                              ("7-9", 7, 9), ("10-14", 10, 14), ("15+", 15, 9999))],
        "active_day_share": describe_ratio([100.0 * x for x in rates]),
        "active_day_share_bins": hist_bins([100.0 * x for x in rates]),
        "note": ("the streak histogram is degenerate by construction: the "
                 "generator logs activity on nearly every enrolled day, so "
                 "almost every student's longest streak equals a whole term "
                 "and cannot separate students — the active-day share is the "
                 "measure that does vary, and the dashboard should use that"),
    }

    # ---- U7 assessments -----------------------------------------------------
    at = db.execute("SELECT assessment_type, COUNT(*) FROM {a} GROUP BY 1 "
                    "ORDER BY 2 DESC, 1".format(a=v("assessments"))).fetchall()
    wd = db.execute("SELECT try_cast(week_due AS INT) FROM {a} "
                    "WHERE week_due IS NOT NULL".format(a=v("assessments"))).fetchall()
    ws = db.execute("""
        SELECT try_cast(weight_pct AS DOUBLE) FROM {a} WHERE weight_pct IS NOT NULL
    """.format(a=v("assessments"))).fetchall()
    sums = db.execute("""
        SELECT offering_id, SUM(try_cast(weight_pct AS DOUBLE)) AS s
        FROM {a} GROUP BY 1
    """.format(a=v("assessments"))).fetchall()
    ok100 = sum(1 for _, s in sums if s is not None and abs(s - 100.0) < 1e-6)
    U["U7"] = {
        "definition": ("assessment structure: item counts per type, due-week "
                       "shape (ordinal), weight sanity check"),
        "assessment_type": describe_nominal(at),
        "week_due": describe_ordinal([x[0] for x in wd], levels=list(range(1, 13))),
        "weight_pct": describe_ratio([x[0] for x in ws], unit="%"),
        "offerings_weight_sum_100": "%d / %d" % (ok100, len(sums)),
    }

    # ---- U8 current-term standing (the week-8 snapshot) ----------------------
    stand = db.execute("""
        WITH en2 AS (
            SELECT b.enrollment_id,
                   SUM(try_cast(x.score AS DOUBLE) * try_cast(a.weight_pct AS DOUBLE) / 100.0)
                     AS num,
                   SUM(CASE WHEN try_cast(x.score AS DOUBLE) IS NOT NULL
                            THEN try_cast(a.weight_pct AS DOUBLE) ELSE 0 END)
                     AS den,
                   COUNT(try_cast(x.score AS DOUBLE)) AS n_graded
            FROM {x} x
            JOIN {a} a USING(assessment_id)
            JOIN en_base b ON b.offering_id = a.offering_id
                          AND b.student_id = x.student_id
            WHERE b.is_current_flag
            GROUP BY 1)
        SELECT CASE WHEN den > 0 THEN 100.0 * num / den END, n_graded FROM en2
    """.format(x=v("submissions"), a=v("assessments"))).fetchall()
    vals = [s for s, _ in stand if s is not None]
    U["U8"] = {
        "definition": ("current standing for live 2026A enrollments = "
                       "100 * sum(score*weight over graded) / sum(weight "
                       "graded so far); the Phase 2 formula, frozen at week 8"),
        "n_enrollments": len(stand),
        "n_with_any_grade": len(vals),
        "standing": describe_ratio(vals),
        "standing_bins": hist_bins(vals),
        "below_pass_line_pct": (r(100.0 * sum(1 for s in vals if s < 40.0)
                                  / len(vals), 2) if vals else None),
        "note": ("a standing, not a final mark — later items are ungraded, "
                 "so it drifts as the term completes"),
    }
    return U
