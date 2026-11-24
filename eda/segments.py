"""eda.segments — Phase 3 section S: department, session-type, credit breaks.

S1 outcome mix + marks per academic department (+ Kruskal-Wallis)
S2 attendance status by session_type: lecture vs lab (+ chi-square)
S3 outcomes and marks by module credit_points (+ Kruskal-Wallis)
"""

from .stats import r
from .tests import kruskal, chi2_test


def section_S(db, v):
    S = {}

    # ---- S1 departments ------------------------------------------------------
    rows = db.execute("""
        SELECT m.department, b.final_result, o.module_code,
               try_cast(m.credit_points AS INT)
        FROM en_base b
        JOIN {o} o ON o.offering_id = b.offering_id
        JOIN {m} m ON m.module_code = o.module_code
        WHERE b.final_result IS NOT NULL
        ORDER BY m.department
    """.format(o=v("course_offerings"), m=v("modules"))).fetchall()
    dep_out = {}
    dep_marks = {}
    mod_dept = {}
    mod_mark = {}
    marks = db.execute("""
        SELECT b.module_code, m.wmark
        FROM en_base b JOIN en_marks m USING(enrollment_id)
        WHERE b.final_result IS NOT NULL AND m.wmark IS NOT NULL
        ORDER BY b.module_code
    """).fetchall()
    for mc, wm in marks:
        mod_mark.setdefault(mc, []).append(wm)
    for dep, res, mc, _cp in rows:
        d = dep_out.setdefault(dep, {"n": 0, "pass_any": 0, "withdrawn": 0})
        d["n"] += 1
        if res in ("Pass", "Distinction"):
            d["pass_any"] += 1
        if res == "Withdrawn":
            d["withdrawn"] += 1
        mod_dept[mc] = dep
    deps = sorted(dep_out)
    per_dep = []
    for d in deps:
        info = dep_out[d]
        dmarks = [wm for mc, wl in mod_mark.items()
                  if mod_dept.get(mc) == d for wm in wl]
        dep_marks[d] = dmarks
        per_dep.append({
            "department": d, "n": info["n"],
            "pass_any_pct": r(100.0 * info["pass_any"] / info["n"], 2),
            "withdrawn_pct": r(100.0 * info["withdrawn"] / info["n"], 2),
            "mean_mark": r(sum(dmarks) / len(dmarks), 2) if dmarks else None,
            "n_marks": len(dmarks),
        })
    kw_dep = kruskal([dep_marks[d] for d in deps], deps)
    S["S1"] = {
        "definition": ("completed-term enrollments grouped by the module's "
                       "academic department: outcome shares + engineered "
                       "marks; KW tests mark differences across departments"),
        "per_department": sorted(per_dep, key=lambda x: -x["pass_any_pct"]),
        "kw_marks_by_department": kw_dep,
    }

    # ---- S2 session type -----------------------------------------------------
    rows = db.execute("""
        SELECT l.session_type, a.status, COUNT(*)
        FROM {a} a JOIN {l} l USING(lecture_id)
        JOIN {o} o USING(offering_id)
        JOIN {t} t ON o.term_id = t.term_id
        WHERE NOT t.is_current
        GROUP BY 1, 2 ORDER BY 1, 2
    """.format(a=v("attendance"), l=v("lectures"), o=v("course_offerings"),
               t=v("terms"))).fetchall()
    st = {}
    for stype, status, n in rows:
        st.setdefault(stype, {})[status] = int(n)
    statuses = ("present", "late", "absent")
    tbl = [[st.get(s, {}).get(stat, 0) for stat in statuses]
           for s in ("lecture", "lab")]
    S["S2"] = {
        "definition": ("attendance status by session type, completed terms; "
                       "chi-square asks whether lecture and lab rows differ"),
        "lecture": {s: st.get("lecture", {}).get(s, 0) for s in statuses},
        "lab": {s: st.get("lab", {}).get(s, 0) for s in statuses},
        "chi2_status_by_session_type": chi2_test(tbl),
    }

    # ---- S3 credit points -----------------------------------------------------
    marks = db.execute("""
        SELECT try_cast(m2.credit_points AS INT), m.wmark
        FROM en_base b
        JOIN {o} o ON o.offering_id = b.offering_id
        JOIN {m2} m2 ON m2.module_code = o.module_code
        JOIN en_marks m USING(enrollment_id)
        WHERE b.final_result IS NOT NULL AND m.wmark IS NOT NULL
    """.format(o=v("course_offerings"), m2=v("modules"))).fetchall()
    rows2 = db.execute("""
        SELECT try_cast(m2.credit_points AS INT), b.final_result, COUNT(*)
        FROM en_base b
        JOIN {o} o ON o.offering_id = b.offering_id
        JOIN {m2} m2 ON m2.module_code = o.module_code
        WHERE b.final_result IS NOT NULL
        GROUP BY 1, 2
    """.format(o=v("course_offerings"), m2=v("modules"))).fetchall()
    cps = sorted({cp for cp, _, _ in rows2 if cp is not None})
    by_credit = []
    credit_marks = {}
    for cp in cps:
        n = sum(cnt for c2, _res, cnt in rows2 if c2 == cp)
        pa = sum(cnt for c2, res, cnt in rows2 if c2 == cp
                 and res in ("Pass", "Distinction"))
        wd = sum(cnt for c2, res, cnt in rows2 if c2 == cp and res == "Withdrawn")
        cmarks = [wm for c2, wm in marks if c2 == cp]
        credit_marks[cp] = cmarks
        by_credit.append({
            "credit_points": cp, "n": int(n),
            "pass_any_pct": r(100.0 * pa / n, 2) if n else None,
            "withdrawn_pct": r(100.0 * wd / n, 2) if n else None,
            "mean_mark": r(sum(cmarks) / len(cmarks), 2) if cmarks else None,
            "n_marks": len(cmarks),
        })
    kw_cp = kruskal([credit_marks[cp] for cp in cps],
                    [str(cp) for cp in cps])
    S["S3"] = {
        "definition": ("completed enrollments grouped by the module's credit "
                       "points (10 / 15 / 20); heavier credit could carry "
                       "more study time — or more pressure"),
        "per_credit": by_credit,
        "kw_marks_by_credit": kw_cp,
        "note": "enrollments in modules with a missing credit value are excluded",
    }
    return S
