"""eda.section_b — VALUES section B: data explanation (B1-B5)."""

from .stats import r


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
