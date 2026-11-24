"""eda.section_g — Phase 3 section G: statistical tests on the main claims.

Each entry takes a claim the dashboard/report already makes and asks "is the
pattern bigger than noise?".  Tests are chosen by measurement level and skew,
per the methodology rules:

  G1  outcome x IMD band group          chi-square + Cramér's V
  G2  marks by attendance tercile       Kruskal-Wallis + eta²_H
  G3  marks by clicks tercile           Kruskal-Wallis + eta²_H
  G4  score-drop flag vs outcome        chi-square + odds ratio
  G5  sleep: deadline vs other weeks    Welch t + Cohen's d
  G6  stress: deadline vs other weeks   Mann-Whitney (ordinal)
  G7  IMD band vs engineered mark       Spearman (ordinal x ratio)
  G8  sleep vs mark                     Spearman
  G9  clicks vs mark                    Spearman
  G10 commute vs attendance rate       Spearman (commuters only)
  G11 stress vs mood                    Spearman (ordinal x ordinal)

A multiple-comparisons note travels with the section: ~11 tests at 0.05
expect roughly one false positive by chance — claims are read for EFFECT
SIZE, not p-value alone.
"""

from .stats import r, tercile_cutpoints, tercile_of
from .tests import (chi2_test, kruskal, welch_t, mannwhitney, spearman,
                    odds_ratio_2x2)

# score threshold for "pass" in binary outcomes
PASS_MARK = 40.0


def section_G(db, v, ctx):
    en_feat = ctx["en_feat"]
    completed = [row for row in en_feat if row["completed"]]
    G = {}

    # ---- G1 outcome x IMD band group (equity claim) ---------------------------
    rows = db.execute("""
        SELECT CASE WHEN try_cast(imd_band AS INT) <= 3 THEN '1-3'
                    WHEN try_cast(imd_band AS INT) <= 7 THEN '4-7'
                    WHEN try_cast(imd_band AS INT) <= 10 THEN '8-10' END,
               CASE WHEN final_result IN ('Pass','Distinction') THEN 'pass_any'
                    ELSE 'other' END, COUNT(*)
        FROM en_base
        WHERE final_result IS NOT NULL
          AND try_cast(imd_band AS INT) IS NOT NULL
        GROUP BY 1, 2 ORDER BY 1, 2
    """).fetchall()
    grid = {}
    for grp, res, n in rows:
        grid.setdefault(grp, {})[res] = int(n)
    tbl = [[grid.get(g, {}).get('pass_any', 0), grid.get(g, {}).get('other', 0)]
           for g in ('1-3', '4-7', '8-10')]
    G["G1"] = chi2_test(tbl)
    if G["G1"]:
        G["G1"]["claim"] = ("equity: outcome differs across IMD band groups "
                            "(pass-any vs not, bands 1-3 / 4-7 / 8-10)")

    # ---- G2/G3 marks by behaviour terciles ------------------------------------
    att_vals = [row["att_rate"] * 100.0 for row in completed
                if row["att_rate"] is not None]
    clk_vals = [row["click_avg"] for row in completed
                if row["click_avg"] is not None]
    att_cuts, clk_cuts = tercile_cutpoints(att_vals), tercile_cutpoints(clk_vals)

    def marks_by_tercile(x_key, cuts):
        buckets = {1: [], 2: [], 3: []}
        for row in completed:
            xv = row[x_key]
            wm = row["wmark"]
            if xv is None or wm is None:
                continue
            xv = xv * 100.0 if x_key == "att_rate" else xv
            t = tercile_of(xv, cuts)
            if t is not None:
                buckets[t].append(wm)
        return [buckets[1], buckets[2], buckets[3]]

    att_marks = marks_by_tercile("att_rate", att_cuts)
    clk_marks = marks_by_tercile("click_avg", clk_cuts)
    G["G2"] = kruskal(att_marks, ["att_T1", "att_T2", "att_T3"])
    if G["G2"]:
        G["G2"]["claim"] = ("behaviour: engineered marks differ across "
                            "attendance terciles (non-parametric, scores "
                            "are skewed)")
    G["G3"] = kruskal(clk_marks, ["clicks_T1", "clicks_T2", "clicks_T3"])
    if G["G3"]:
        G["G3"]["claim"] = ("behaviour: engineered marks differ across "
                            "engagement (clicks) terciles")

    # ---- G4 score-drop flag vs outcome ----------------------------------------
    items_by_en = ctx["items_by_en"]
    flagged, unflagged = [], []
    for row in completed:
        its = items_by_en.get(row["enrollment_id"])
        graded = [s for _, s, _ in its if s is not None] if its else []
        if len(graded) < 4:
            continue
        hit = (graded[-1] + graded[-2]) / 2.0 < (graded[-3] + graded[-4]) / 2.0 - 5.0
        passed = row["result"] in ("Pass", "Distinction")
        (flagged if hit else unflagged).append(passed)
    if flagged and unflagged:
        tbl4 = [[sum(flagged), len(flagged) - sum(flagged)],
                [sum(unflagged), len(unflagged) - sum(unflagged)]]
        G["G4"] = chi2_test(tbl4)
        G["G4"]["odds_ratio"] = odds_ratio_2x2(tbl4)
        G["G4"]["claim"] = ("early warning: the score-drop flag carries "
                            "information about the final outcome "
                            "(pass-any vs not)")

    # ---- G5/G6 wellbeing around deadline weeks ---------------------------------
    sleep = db.execute("""
        SELECT ww.sleep_hours,
               CASE WHEN d.w IS NOT NULL THEN 1 ELSE 0 END AS dl
        FROM wb_week ww
        LEFT JOIN deadline_weeks d
          ON d.student_id = ww.student_id AND d.term_id = ww.term_id AND d.w = ww.w
        WHERE ww.sleep_hours IS NOT NULL
    """).fetchall()
    dl_sleep = [x[0] for x in sleep if x[1] == 1]
    ot_sleep = [x[0] for x in sleep if x[1] == 0]
    G["G5"] = welch_t(dl_sleep, ot_sleep)
    if G["G5"]:
        G["G5"]["claim"] = ("wellbeing: mean sleep differs in deadline weeks "
                            "vs other weeks (ratio scale, both groups large)")
    stress = db.execute("""
        SELECT try_cast(ww.stress_level AS INT),
               CASE WHEN d.w IS NOT NULL THEN 1 ELSE 0 END AS dl
        FROM wb_week ww
        LEFT JOIN deadline_weeks d
          ON d.student_id = ww.student_id AND d.term_id = ww.term_id AND d.w = ww.w
        WHERE ww.stress_level IS NOT NULL
    """).fetchall()
    G["G6"] = mannwhitney([x[0] for x in stress if x[1] == 1],
                          [x[0] for x in stress if x[1] == 0])
    if G["G6"]:
        G["G6"]["claim"] = ("wellbeing: stress level shifts in deadline "
                            "weeks (ordinal 1-5 -> rank test, never a t-test)")

    # ---- G7-G11 correlation slices ---------------------------------------------
    mk = db.execute("""
        SELECT try_cast(b.imd_band AS INT), m.wmark,
               CASE WHEN ck.days > 0 THEN 1.0 * ck.clicks_sum / ck.days END AS click_avg
        FROM en_base b
        JOIN en_marks m USING(enrollment_id)
        LEFT JOIN en_clicks ck USING(enrollment_id)
        WHERE b.final_result IS NOT NULL AND m.wmark IS NOT NULL
    """).fetchall()
    band_vals = [x[0] for x in mk if x[0] is not None]
    mark_vals = [x[1] for x in mk if x[0] is not None]
    G["G7"] = spearman(band_vals, mark_vals)
    if G["G7"]:
        G["G7"]["claim"] = ("equity: IMD band and engineered mark move "
                            "together monotonically (ordinal x ratio -> rho)")
    G["G9"] = spearman([x[2] for x in mk], [x[1] for x in mk])
    if G["G9"]:
        G["G9"]["claim"] = ("behaviour: engagement and marks rise together "
                            "(monotone check for the tercile gradient)")

    sleep_pairs = db.execute("""
        SELECT s.s_corr, t.avg_mark FROM
          (SELECT student_id, term_id, AVG(sleep_hours) AS s_corr
           FROM wb_week GROUP BY 1, 2) s
        JOIN
          (SELECT b.student_id, b.term_id, AVG(m.wmark) AS avg_mark
           FROM en_base b JOIN en_marks m USING(enrollment_id)
           WHERE b.final_result IS NOT NULL
             AND b.student_id IN (SELECT DISTINCT student_id FROM wb_week)
           GROUP BY 1, 2) t
          USING(student_id, term_id)
        WHERE s.s_corr IS NOT NULL AND t.avg_mark IS NOT NULL
    """).fetchall()
    G["G8"] = spearman([x[0] for x in sleep_pairs], [x[1] for x in sleep_pairs])
    if G["G8"]:
        G["G8"]["claim"] = ("wellbeing: longer-sleeping students finish with "
                            "better marks (per student-term pair)")

    att_rows = db.execute("""
        SELECT try_cast(s2.commute_minutes AS DOUBLE), f.att_rate
        FROM en_feat f JOIN en_base b USING(enrollment_id)
        JOIN {s2} s2 ON s2.student_id = b.student_id
        WHERE b.final_result IS NOT NULL AND s2.campus_resident = 0
          AND try_cast(s2.commute_minutes AS DOUBLE) IS NOT NULL
          AND f.att_rate IS NOT NULL
    """.format(s2=v("students"))).fetchall()
    G["G10"] = spearman([x[0] for x in att_rows], [x[1] for x in att_rows])
    if G["G10"]:
        G["G10"]["claim"] = ("access: among commuters, a longer commute and "
                             "lower attendance move together")

    sm = db.execute("""
        SELECT try_cast(stress_level AS INT), try_cast(mood AS INT)
        FROM {w} WHERE stress_level IS NOT NULL AND mood IS NOT NULL
    """.format(w=v("wellbeing"))).fetchall()
    G["G11"] = spearman([x[0] for x in sm], [x[1] for x in sm])
    if G["G11"]:
        G["G11"]["claim"] = ("instrument sanity: stress and mood move in "
                             "opposite directions (they are two views of the "
                             "same diary day)")

    G["_meta"] = {
        "n_tests": sum(1 for k, t in G.items()
                       if isinstance(t, dict) and "test" in t),
        "multiple_comparisons_note": ("about a dozen tests at alpha=0.05 "
                                      "expect ~1 significant result by pure "
                                      "chance — every claim is read together "
                                      "with its effect size and the plot "
                                      "that shows the pattern"),
        "alpha": 0.05,
    }
    return G
