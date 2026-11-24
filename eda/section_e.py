"""eda.section_e — VALUES section E: wellbeing (E1-E3)."""

from .stats import r, pearson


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
