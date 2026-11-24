"""eda.section_d — VALUES section D: equity (D1-D5)."""

from .stats import r, pearson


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
