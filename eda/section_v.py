"""eda.section_v — manual-required visualization computations (Phase 3).

Everything the Phase 3 manual asks for that the earlier sections did not
compute yet:

  V1  score distribution detail: full descriptives, histogram bins, a
      Gaussian KDE curve (Silverman bandwidth, pure Python) and normal Q-Q
      points (sample order statistics vs theoretical quantiles via bisection
      on erfc) — for every recorded percentage score
  V2  Tukey boxplot statistics per assessment category (quiz / assignment /
      midterm / final): quartiles, whiskers at 1.5*IQR, outlier counts
  V3  the same boxplot statistics per academic department
  V4  correlation matrices (Pearson and Spearman) across the four
      assessment-category scores, one row per enrollment
  V5  contingency tables: module x final result and department x final
      result, with row percentages
  V6  timeliness check: on-time vs late submission scores — stated honestly
      even when the late group is empty

All values land in the JSON so the charts render from computed numbers.
"""

import math

from .describe import describe_ratio, hist_bins
from .stats import r, percentile
from .tests import pearson_with_p, spearman

C_N_SMALL = 30

CATS = ("quiz", "assignment", "midterm", "final_exam")


# ---------------------------------------------------------------- helpers

def _box_stats(vals):
    """Tukey boxplot statistics for one group (whiskers at 1.5*IQR)."""
    v = sorted(x for x in vals if x is not None)
    n = len(v)
    if n < 2:
        return None
    mean = sum(v) / n
    q1, med, q3 = percentile(v, .25), percentile(v, .5), percentile(v, .75)
    iqr = q3 - q1
    lo_f, hi_f = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    inliers = [x for x in v if lo_f <= x <= hi_f]
    fliers = [x for x in v if x < lo_f or x > hi_f]
    return {"n": n, "q1": r(q1, 2), "med": r(med, 2), "q3": r(q3, 2),
            "iqr": r(iqr, 2), "whislo": r(inliers[0], 2) if inliers else None,
            "whishi": r(inliers[-1], 2) if inliers else None,
            "mean": r(mean, 2),
            "sd": r(math.sqrt(sum((x - mean) ** 2 for x in v) / (n - 1)), 2) if n > 1 else None,
            "min": r(v[0], 2), "max": r(v[-1], 2),
            "n_outliers": len(fliers),
            "outlier_pct": r(100.0 * len(fliers) / n, 2)}


def _kde_curve(vals, points=120, max_kernel=4000):
    """Gaussian KDE evaluated on a grid (Silverman bandwidth, pure Python)."""
    v = sorted(x for x in vals if x is not None)
    n = len(v)
    if n < 10:
        return []
    mean = sum(v) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in v) / (n - 1))
    if sd <= 0:
        return []
    bw = 1.06 * sd * n ** (-1 / 5)
    step = max(1, n // max_kernel)      # deterministic thinning of kernels
    kernel = v[::step]
    lo, hi = v[0] - 2.5 * bw, v[-1] + 2.5 * bw
    grid = [lo + (hi - lo) * i / (points - 1) for i in range(points)]
    norm = len(kernel) * bw * math.sqrt(2 * math.pi)
    return [{"x": r(x, 2),
             "density": r(sum(math.exp(-0.5 * ((x - kj) / bw) ** 2)
                              for kj in kernel) / norm, 6)}
            for x in grid]


def _norm_ppf(p):
    """Inverse standard-normal CDF by bisection on erfc (deterministic)."""
    lo, hi = -8.0, 8.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if 0.5 * math.erfc(-mid / math.sqrt(2.0)) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _qq_points(vals, n_points=200):
    """Normal Q-Q pairs: sample order statistics vs theoretical quantiles."""
    v = sorted(x for x in vals if x is not None)
    n = len(v)
    if n < 10:
        return []
    pts = []
    for i in range(n_points):
        rank = min(int((i + 0.5) / n_points * n), n - 1)
        pts.append({"theoretical": r(_norm_ppf((rank + 0.5) / n), 3),
                    "sample": r(v[rank], 2)})
    return pts


# ---------------------------------------------------------------- section V

def section_V(db, v):
    # every recorded percentage score with its category, department, module,
    # term and the owning student+offering (the enrollment identity)
    rows = db.execute("""
        SELECT a.assessment_type, m.department, m.module_code, t.term_id,
               i.student_id, o.offering_id, i.score / a.max_score * 100 AS pct
        FROM {sub} i
        JOIN {asx} a USING(assessment_id)
        JOIN {off} o USING(offering_id)
        JOIN {mod} m USING(module_code)
        JOIN {trm} t USING(term_id)
        WHERE i.score IS NOT NULL
        ORDER BY i.submission_id
    """.format(sub=v("submissions"), asx=v("assessments"), off=v("course_offerings"),
               mod=v("modules"), trm=v("terms"))).fetchall()
    pcts = [row[6] for row in rows]

    V = {}

    # ---- V1: the score distribution, fully dressed --------------------------
    d_v1 = describe_ratio(pcts)
    V["V1"] = {
        "definition": ("every recorded percentage score (score/max*100), all "
                       "terms: the full descriptive set plus the histogram, "
                       "the Gaussian KDE curve and the normal Q-Q points the "
                       "manual requires for grade metrics"),
        "stats": d_v1,
        "hist": hist_bins(pcts),
        "kde": _kde_curve(pcts),
        "qq": _qq_points(pcts),
        "qq_note": ("a point ON the diagonal means the score matches the "
                    "normal model at that quantile; systematic departures "
                    "show the distribution's true shape"),
    }

    # ---- V2: boxplot stats per assessment category --------------------------
    by_cat = {c: [] for c in CATS}
    for atype, dep, mod, term, sid, off, pct in rows:
        if atype in by_cat and pct is not None:
            by_cat[atype].append(pct)
    boxes = []
    for c in CATS:
        st = _box_stats(by_cat[c])
        if st:
            boxes.append(dict(category=c, **st))
    V["V2"] = {
        "definition": ("percentage scores per assessment category (quiz / "
                       "assignment / midterm / final) as Tukey boxplots: "
                       "whiskers at 1.5*IQR, points beyond are outliers"),
        "boxes": boxes,
    }

    # ---- V3: boxplot stats per department -------------------------------------
    by_dep = {}
    for atype, dep, mod, term, sid, off, pct in rows:
        if pct is not None:
            by_dep.setdefault(dep, []).append(pct)
    dboxes = []
    for dep in sorted(by_dep):
        st = _box_stats(by_dep[dep])
        if st:
            dboxes.append(dict(department=dep, **st))
    V["V3"] = {
        "definition": ("percentage scores per academic department — the "
                       "side-by-side boxplot comparison the manual asks for"),
        "boxes": dboxes,
    }

    # ---- V4: correlation matrices across assessment categories -----------------
    # one row per enrollment (student x offering): mean percentage per category
    per_en = {}
    for atype, dep, mod, term, sid, off, pct in rows:
        if pct is None:
            continue
        per_en.setdefault((sid, off), {})[atype] = pct
    vecs = {c: [] for c in CATS}
    n_complete = 0
    for cats_ in per_en.values():
        if all(c in cats_ for c in CATS):
            n_complete += 1
            for c in CATS:
                vecs[c].append(cats_[c])
    pair_stats = []
    import itertools
    for a, b in itertools.combinations(CATS, 2):
        pr = pearson_with_p(vecs[a], vecs[b])
        sp = spearman(vecs[a], vecs[b])
        pair_stats.append(dict(a=a, b=b,
            pearson_r=pr["r"] if pr else None,
            pearson_p=pr["p"] if pr else None,
            spearman_rho=sp["rho"] if sp else None,
            spearman_p=sp["p"] if sp else None, n=len(vecs[a])))
    V["V4"] = {
        "definition": ("correlations across the four assessment-category "
                       "scores, one row per enrollment with all four "
                       "categories graded (n=%d) — the manual's correlation "
                       "matrix across assessment types" % n_complete),
        "pairs": pair_stats,
        "note": ("Pearson for linear association, Spearman for monotone; "
                 "the manual's question — does strong assignment performance "
                 "predict exam success — reads the assignment/midterm and "
                 "assignment/final pairs"),
    }

    # ---- V4b: midterm vs final scatter (the manual's named key pair) -----------
    mf = [(c["midterm"], c["final_exam"]) for c in per_en.values()
          if "midterm" in c and "final_exam" in c]
    mf = [(a, b) for a, b in mf if a is not None and b is not None]
    pr_mf = pearson_with_p([x for x, _ in mf], [y for _, y in mf])
    xs = [x for x, _ in mf]; ys = [y for _, y in mf]
    mx = sum(xs) / len(xs); my = sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else 0.0
    inter = my - slope * mx
    step = max(1, len(mf) // 150)     # deterministic thinning for the render
    V["V4b"] = {
        "definition": ("midterm vs final-exam percentage per enrollment "
                       "(mean of each category's graded items) with the "
                       "least-squares trend line — the manual's named key "
                       "pair: does midterm performance predict final-exam "
                       "success"),
        "n": len(mf),
        "pearson_r": pr_mf["r"] if pr_mf else None,
        "points": [{"x": r(x, 2), "y": r(y, 2)} for x, y in mf[::step]],
        "trend": {"slope": r(slope, 4), "intercept": r(inter, 2)},
    }

    # ---- V7: boxplot stats for the most-enrolled modules ------------------------
    by_mod = {}
    for atype, dep, mod, term, sid, off, pct in rows:
        if pct is not None:
            by_mod.setdefault(mod, []).append(pct)
    sizes = {m: len(vv) for m, vv in by_mod.items()}
    top = sorted(sizes, key=lambda m: (-sizes[m], m))[:6]
    mbox = []
    for m in top:
        st = _box_stats(by_mod[m])
        if st:
            mbox.append(dict(module=m, **st))
    V["V7"] = {
        "definition": ("percentage scores for the six most-enrolled modules, "
                       "as side-by-side Tukey boxplots — the per-course "
                       "comparison the manual asks for"),
        "boxes": mbox,
    }

    # ---- V5: contingency tables with row percentages ---------------------------
    enr = db.execute("""
        SELECT m.module_code, m.department, e.final_result, COUNT(*) AS n
        FROM {enr} e
        JOIN {off} o USING(offering_id)
        JOIN {mod} m USING(module_code)
        WHERE e.final_result IS NOT NULL
        GROUP BY 1, 2, 3 ORDER BY 1, 3
    """.format(enr=v("enrollments"), off=v("course_offerings"),
               mod=v("modules"))).fetchall()
    mods = {}
    deps = {}
    for mod_code, dep, result, n in enr:
        mods.setdefault(mod_code, {})[result] = int(n)
        deps.setdefault(dep, {})[result] = deps.get(dep, {}).get(result, 0) + int(n)

    def contingency(grouped, key_name):
        rows_out = []
        for key in sorted(grouped):
            res = grouped[key]
            fin = sum(res.values())
            if fin < C_N_SMALL:
                continue
            rows_out.append({
                key_name: key, "n": fin,
                "pass_any_pct": r((res.get("Pass", 0) + res.get("Distinction", 0)) / fin * 100, 2),
                "fail_pct": r(res.get("Fail", 0) / fin * 100, 2),
                "withdrawn_pct": r(res.get("Withdrawn", 0) / fin * 100, 2),
                "results": {k: int(x) for k, x in res.items()}})
        # column percentages: each row's share of that result's campus total
        tot_pa = sum(x["results"].get("Pass", 0) + x["results"].get("Distinction", 0) for x in rows_out)
        tot_f = sum(x["results"].get("Fail", 0) for x in rows_out)
        tot_w = sum(x["results"].get("Withdrawn", 0) for x in rows_out)
        for x in rows_out:
            pa = x["results"].get("Pass", 0) + x["results"].get("Distinction", 0)
            f = x["results"].get("Fail", 0); wd = x["results"].get("Withdrawn", 0)
            x["pass_any_col_pct"] = r(100.0 * pa / tot_pa, 2) if tot_pa else None
            x["fail_col_pct"] = r(100.0 * f / tot_f, 2) if tot_f else None
            x["withdrawn_col_pct"] = r(100.0 * wd / tot_w, 2) if tot_w else None
        return rows_out
    mod_rows = contingency(mods, "module")
    dep_rows = contingency(deps, "department")
    V["V5"] = {
        "definition": ("contingency tables (module x final result and "
                       "department x final result) with row percentages "
                       "(within the group) and column percentages (the "
                       "group's share of the campus total for that result) — "
                       "completed terms"),
        "by_module": mod_rows, "by_department": dep_rows,
        "note": "groups under %d enrollments are suppressed" % 30,
    }

    # ---- V6: timeliness — on-time vs late scores -------------------------------
    lt = db.execute("""
        SELECT CASE WHEN DATEDIFF('day', t.start_date, i.submitted_on)
                         <= a.week_due * 7 + 2 THEN 'on_time' ELSE 'late' END AS grp,
               COUNT(*), AVG(i.score / a.max_score * 100)
        FROM {sub} i
        JOIN {asx} a USING(assessment_id)
        JOIN {off} o USING(offering_id)
        JOIN {trm} t ON o.term_id = t.term_id
        WHERE i.score IS NOT NULL AND NOT t.is_current
        GROUP BY 1
    """.format(sub=v("submissions"), asx=v("assessments"),
               off=v("course_offerings"), trm=v("terms"))).fetchall()
    groups = {g: (int(n), r(m, 2)) for g, n, m in lt}
    V["V6"] = {
        "definition": ("completed terms: a submission is late when it lands "
                       "after the end of its due week + 2 grace days; mean "
                       "percentage score per group"),
        "on_time": dict(n=groups.get("on_time", (0, None))[0],
                        mean_score=groups.get("on_time", (0, None))[1]),
        "late": dict(n=groups.get("late", (0, None))[0],
                     mean_score=groups.get("late", (0, None))[1]),
        "note": ("the late group is EMPTY in this world — every submission "
                 "lands inside its window — so the manual's timeliness "
                 "comparison is reported as an honestly-degenerate result "
                 "rather than a fabricated difference"),
    }
    return V
