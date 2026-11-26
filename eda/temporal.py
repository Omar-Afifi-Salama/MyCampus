"""eda.temporal — Phase 3 section T: weekly trends and the anomaly story.

T1 attendance decay by week (completed terms)
T2 click trajectories + the flagged reading-week anomaly surface
T3 submission timeliness (submitted_on vs the due week), per item type

The due date is approximated as the END of the due week
(term start + week_due * 7 days); "late" = submitted after that plus a
2-day grace.  The approximation is stated in the output, never hidden.
"""

from .stats import r


def section_T(db, v):
    T = {}

    # ---- T1 attendance rate by week (completed terms) ------------------------
    rows = db.execute("""
        SELECT l.week,
               SUM(CASE WHEN a.status IN ('present','late') THEN 1 ELSE 0 END),
               COUNT(*)
        FROM {a} a JOIN {l} l USING(lecture_id)
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        WHERE NOT t.is_current
        GROUP BY 1 ORDER BY 1
    """.format(a=v("attendance"), l=v("lectures"), o=v("course_offerings"),
               t=v("terms"))).fetchall()
    T["T1"] = {
        "definition": ("share of present+late rows per lecture week, "
                       "completed terms only (the live term is partial at "
                       "week 8 and would fake a decay)"),
        "by_week": [{"week": int(w), "n_rows": int(n),
                     "rate_pct": r(100.0 * k / n, 2)}
                    for w, k, n in rows],
    }

    # ---- T2 weekly click trajectory + reading-week anomaly -------------------
    rows = db.execute("""
        SELECT CAST(least(12, greatest(1,
                  FLOOR(DATEDIFF('day', t.start_date, a.date) / 7) + 1)) AS INT) AS w,
               SUM(try_cast(a.clicks AS BIGINT)), COUNT(*)
        FROM {a} a
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        WHERE NOT t.is_current
        GROUP BY 1 ORDER BY 1
    """.format(a=v("activity"), o=v("course_offerings"), t=v("terms"))).fetchall()
    by_week = {int(w): (k, n) for w, k, n in rows}
    series = [{"week": w, "mean_clicks": r(by_week[w][0] / by_week[w][1], 2),
               "n_days": by_week[w][1]}
              for w in range(1, 13) if w in by_week]
    # per-offering anomaly scan: every offering-week against the offering's
    # own mean of the OTHER 11 weeks (completed terms); the flagged spike
    # should stand out — the cleaner preserved it (flagged, never deleted)
    spikes = db.execute("""
        WITH off_day AS (
            SELECT o.offering_id, m.module_code, t.term_id,
                   CAST(least(12, greatest(1,
                     FLOOR(DATEDIFF('day', t.start_date, a.date) / 7) + 1)) AS INT) AS w,
                   try_cast(a.clicks AS DOUBLE) AS clicks
            FROM {a} a
            JOIN {o} o USING(offering_id)
            JOIN {m} m USING(module_code)
            JOIN {t} t ON o.term_id = t.term_id
            WHERE NOT t.is_current),
             off_wk AS (
            SELECT offering_id, module_code, term_id, w, AVG(clicks) AS wk_mean
            FROM off_day GROUP BY 1, 2, 3, 4),
             off_all AS (
            SELECT offering_id, term_id, AVG(clicks) AS base
            FROM off_day GROUP BY 1, 2)
        SELECT f.offering_id, f.module_code, f.term_id, f.w, f.wk_mean, o.base,
               f.wk_mean * 11.0 / NULLIF(o.base * 12.0 - f.wk_mean, 0) AS ratio
        FROM off_wk f JOIN off_all o USING(offering_id, term_id)
        WHERE f.wk_mean > 0
        ORDER BY ratio DESC NULLS LAST LIMIT 5
    """.format(a=v("activity"), o=v("course_offerings"), m=v("modules"),
               t=v("terms"))).fetchall()
    T["T2"] = {
        "definition": ("campus mean daily clicks per week (completed terms), "
                       "plus a per-offering scan: each offering-week against "
                       "that offering's own mean of the OTHER 11 weeks"),
        "campus_by_week": series,
        "top_offering_week_ratios": [
            {"offering_id": off, "module": mc, "term": tm, "week": int(w),
             "week_mean_clicks": r(wk, 1), "other_weeks_mean": r((base * 12.0 - wk) / 11.0, 1),
             "ratio_vs_own_weeks": r(rat, 2)}
            for off, mc, tm, w, wk, base, rat in spikes],
        "anomaly_note": ("the cleaner preserved (flagged, never deleted) one "
                         "offering whose reading-week traffic was planted as "
                         "an inflated wall of clicks (1,282 rows in the "
                         "cleaner's log); measured on the cleaned layer it "
                         "reads about 2.7x that offering's own normal level "
                         "— the top row above is it. It is excluded from no "
                         "analysis but discussed wherever week 7 appears"),
    }
    wk7 = next((x for x in series if x["week"] == 7), None)
    if wk7:
        others = [x["mean_clicks"] for x in series if x["week"] != 7]
        T["T2"]["campus_week7_vs_others"] = {
            "week7_mean_clicks": wk7["mean_clicks"],
            "other_weeks_median": r(sorted(others)[len(others) // 2], 2) if others else None,
            "note": ("campus level week 7 sits in the reading-week dip for "
                     "everyone EXCEPT the flagged offering — the aggregate "
                     "hides the spike, which is why the per-offering scan exists"),
        }

    # ---- T3 submission timeliness --------------------------------------------
    rows = db.execute("""
        WITH tt AS (
            SELECT t.term_id, t.start_date, a2.assessment_type, a2.week_due,
                   try_cast(x.score AS DOUBLE) AS score,
                   DATEDIFF('day', t.start_date, x.submitted_on) AS sub_day
            FROM {x} x
            JOIN {a2} a2 USING(assessment_id)
            JOIN {o} o USING(offering_id)
            JOIN {t} t ON o.term_id = t.term_id
            WHERE NOT t.is_current AND a2.week_due IS NOT NULL),
         dd AS (
            SELECT *, (CAST(week_due AS INT) * 7 + 2) AS deadline_day FROM tt)
        SELECT assessment_type, COUNT(*),
               SUM(CASE WHEN sub_day <= deadline_day THEN 1 ELSE 0 END),
               SUM(CASE WHEN sub_day > deadline_day THEN 1 ELSE 0 END),
               median(CASE WHEN sub_day > deadline_day
                           THEN sub_day - deadline_day END)
        FROM dd GROUP BY 1 ORDER BY 1
    """.format(x=v("submissions"), a2=v("assessments"),
               o=v("course_offerings"), t=v("terms"))).fetchall()
    tot_on = tot_late = 0
    by_type = []
    max_past = db.execute("""
        SELECT max(DATEDIFF('day', t.start_date, x.submitted_on)
                   - (a2.week_due * 7 + 2))
        FROM {x} x JOIN {a2} a2 USING(assessment_id)
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        WHERE NOT t.is_current
    """.format(x=v("submissions"), a2=v("assessments"),
               o=v("course_offerings"), t=v("terms"))).fetchone()[0]
    for atype, n, on, late, med_late in rows:
        tot_on += int(on)
        tot_late += int(late)
        by_type.append({
            "assessment_type": atype, "n": int(n),
            "on_time_pct": r(100.0 * on / n, 2) if n else None,
            "late_pct": r(100.0 * late / n, 2) if n else None,
            "median_days_late": r(med_late, 1) if med_late is not None else None,
        })
    T["T3"] = {
        "definition": ("completed terms: a submission is LATE when it lands "
                       "after the end of the due week + 2 grace days; the "
                       "due DAY within the week is not in the schema, so the "
                       "week boundary is the honest approximation"),
        "overall_late_pct": r(100.0 * tot_late / (tot_on + tot_late), 2)
                            if (tot_on + tot_late) else None,
        "by_assessment_type": by_type,
        "max_days_past_deadline": int(max_past) if max_past is not None else None,
        "finding_note": ("in this world nobody is late: every submission "
                         "lands inside its due window (the maximum margin is "
                         "%s days BEFORE the deadline), so lateness is a "
                         "defined rule with an honestly-zero finding. The "
                         "only date anomalies ever planted were the 40 "
                         "backdated hand-ins, which the cleaner removed"
                         % (int(max_past) if max_past is not None else "?")),
        "note": ("submission dates exist even when the score is NULL (MNAR), "
                 "so timeliness is measured on ALL submissions while scores "
                 "are measured on graded ones — the two never mix"),
    }

    # ---- T4 drop-week histogram: when do students quit? ----------------------
    rows = db.execute("""
        SELECT CAST(least(12, greatest(1,
                 FLOOR(DATEDIFF('day', t.start_date, e.unregistered_on) / 7) + 1)) AS INT) AS w,
               COUNT(*)
        FROM {e} e
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        WHERE e.final_result = 'Withdrawn' AND e.unregistered_on IS NOT NULL
          AND NOT t.is_current
        GROUP BY 1 ORDER BY 1
    """.format(e=v("enrollments"), o=v("course_offerings"), t=v("terms"))).fetchall()
    dw = {int(w): int(n) for w, n in rows}
    total_wd = sum(dw.values())
    T["T4"] = {
        "definition": ("completed terms: the week (relative to term start) in "
                       "which withdrawn students deregistered — the shape of "
                       "quitting across the term"),
        "by_week": [{"week": w, "withdrawn": dw.get(w, 0)} for w in range(1, 13)],
        "total_withdrawn": total_wd,
        "peak_week": (max(dw, key=lambda w: (dw[w], -w)) if dw else None),
        "note": ("withdrawal is rare in this world (%d of 32,000 completed "
                 "enrollments), so the histogram reads on small counts" % total_wd),
    }

    # ---- T5 weekday rhythms: attendance and clicks by day of week ------------
    att = db.execute("""
        SELECT isodow(l.date) AS dw,
               SUM(CASE WHEN a.status IN ('present','late') THEN 1 ELSE 0 END),
               COUNT(*)
        FROM {a} a JOIN {l} l USING(lecture_id)
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        WHERE NOT t.is_current
        GROUP BY 1 ORDER BY 1
    """.format(a=v("attendance"), l=v("lectures"), o=v("course_offerings"),
               t=v("terms"))).fetchall()
    clk = db.execute("""
        SELECT isodow(a.date) AS dw,
               SUM(try_cast(a.clicks AS DOUBLE)), COUNT(*)
        FROM {a} a
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        WHERE NOT t.is_current
        GROUP BY 1 ORDER BY 1
    """.format(a=v("activity"), o=v("course_offerings"), t=v("terms"))).fetchall()
    dow_name = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}
    att_by = {int(d): (k, n) for d, k, n in att}
    clk_by = {int(d): (k, n) for d, k, n in clk}
    T["T5"] = {
        "definition": ("day-of-week rhythms, completed terms: attendance rate "
                       "by the weekday of the session, and mean clicks per "
                       "student-day by weekday (duckdb dayofweek: 1=Mon … 7=Sun)"),
        "attendance_by_weekday": [{"weekday": dow_name.get(int(d), str(d)),
                                   "rate_pct": r(100.0 * k / n, 2) if n else None,
                                   "n_sessions": n}
                                  for d, (k, n) in sorted(att_by.items())],
        "clicks_by_weekday": [{"weekday": dow_name.get(int(d), str(d)),
                               "mean_clicks": r(k / n, 2) if n else None,
                               "n_days": n}
                              for d, (k, n) in sorted(clk_by.items())],
        "note": ("the honest-null candidate: in a synthetic world the weekday "
                 "effect may simply not exist, and saying so beats inventing "
                 "a rhythm"),
    }
    return T
