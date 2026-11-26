"""college.py — institution-wide views for the college persona.

Same rules as the rest of the dashboard: computed from the cleaned layer,
thresholds from config, counts shown beside every rate, and the MNAR bias
carried on every average of recorded scores.
"""
from functools import lru_cache
import pandas as pd
from . import config as C
from .data import T, _bool, _stats, _hist, r1, nz, activity_totals


@lru_cache(maxsize=1)
def _act_by_term():
    """Total clicks and record count per term (activity.csv read once)."""
    df = pd.read_csv(C.DATA_DIR / "activity.csv", usecols=["offering_id", "clicks"],
                     dtype={"offering_id": str})
    df = df.merge(T("course_offerings")[["offering_id", "term_id"]].drop_duplicates(),
                  on="offering_id")
    return df.groupby("term_id").agg(total=("clicks", "sum"), rows=("clicks", "size"))


@lru_cache(maxsize=1)
def _all_scores():
    """Every graded submission with its module and term attached (one merge)."""
    a = T("assessments")[["assessment_id", "offering_id", "max_score", "week_due"]]
    s = T("submissions")[["assessment_id", "score"]]
    s = s.merge(a, on="assessment_id")
    s["pct"] = s.score / s.max_score * 100
    return s.merge(T("course_offerings")[["offering_id", "module_code", "term_id"]],
                   on="offering_id")


@lru_cache(maxsize=1)
def _mnar_count():
    """How many submission rows have no recorded score (the MNAR holes)."""
    s = T("submissions")
    return int(s.score.isna().sum()), int(len(s))


@lru_cache(maxsize=1)
def _enr_module_term():
    """Enrollments with module + term attached (completed = has final_result)."""
    e = T("enrollments")
    e = (e.merge(T("course_offerings")[["offering_id", "module_code", "term_id"]],
                 on="offering_id")
          .merge(T("modules")[["module_code", "title"]], on="module_code")
          .merge(T("terms")[["term_id", "term_name", "start_date", "is_current"]],
                 on="term_id"))
    e["cur"] = _bool(e.is_current)
    return e


def _outcome_mix(res):
    fin = sum(res.values()) or None
    return dict(n=fin or 0,
                pass_pct=r1((res.get("Pass", 0) + res.get("Distinction", 0)) / fin * 100) if fin else None,
                fail_pct=r1(res.get("Fail", 0) / fin * 100) if fin else None,
                withdrawn_pct=r1(res.get("Withdrawn", 0) / fin * 100) if fin else None)


def campus_home():
    e = _enr_module_term()
    cur = e[e.cur & e.unregistered_on.isna()]
    done = e[~e.cur & e.final_result.notna()]
    mix = _outcome_mix(done.final_result.value_counts().to_dict())
    att = T("attendance"); lec = T("lectures")
    a = att[att.lecture_id.isin(lec.lecture_id)]
    a = a.assign(s=a.status.astype(str).str.lower())
    att_rate = r1((~a.s.eq("absent")).mean() * 100)
    mnar, subs = _mnar_count()
    # module watch: fail rate above the line (completed terms, n >= 30);
    # `done` already carries title (joined in _enr_module_term)
    comp = done
    g = comp.groupby(["module_code", "title"]).final_result.agg(
        n="count", fail=lambda x: int((x.astype(str) == "Fail").sum())).reset_index()
    g["fail_pct"] = (g.fail / g.n * 100).round(1)
    watch = g[(g.n >= C.N_SMALL) & (g.fail_pct > C.FAIL_WATCH_PCT)] \
        .sort_values("fail_pct", ascending=False)
    watch = [dict(code=r.module_code, title=r.title, fail_pct=r.fail_pct, n=int(r.n))
             for _, r in watch.iterrows()]
    # equity check: pooled pass-any gap, bands 8-10 vs 1-3
    eq = equity()["gap"]
    level, text = "info", f"IMD gap {eq['gap_pp']} pp (bands 8-10 vs 1-3), Cramér's V {eq['cramers_v']}."
    if abs(eq["gap_pp"]) > C.GAP_WATCH_PP:
        level, text = "warn", text + " It is above the 5 pp watch line."
    alerts = [dict(level="warn", kind="Module watch",
                   text=f"{w['code']} {w['title']}: {w['fail_pct']}% failed over {w['n']} enrollments.")
              for w in watch[:4]]
    alerts.append(dict(level=level, kind="Equity", text=text))
    alerts.append(dict(level="info", kind="Data quality",
        text=f"{r1(mnar / subs * 100)}% of submission scores are missing (mostly low ones), so every "
             f"average on these screens runs high. Reading-week clicks for ART230 (2024B) are a flagged "
             f"anomaly, preserved on purpose."))
    return dict(week=C.CURRENT_WEEK,
        students_now=int(cur.student_id.nunique()), courses_now=int(cur.offering_id.nunique()),
        pass_pct=mix["pass_pct"], withdrawn_pct=mix["withdrawn_pct"],
        mean_score=r1(_all_scores().pct.mean()), attendance_rate=att_rate,
        missing_pct=r1(mnar / subs * 100), n_submissions=subs,
        results={k: int(v) for k, v in done.final_result.value_counts().items()},
        module_watch=watch, alerts=alerts)


def modules_table():
    """All 40 modules with outcome rates and mean recorded score (completed terms)."""
    e = _enr_module_term()
    done = e[~e.cur & e.final_result.notna()]
    g = done.groupby(["module_code", "title"]).final_result.agg(
        n="count", fail=lambda x: int((x.astype(str) == "Fail").sum()),
        wd=lambda x: int((x.astype(str) == "Withdrawn").sum()),
        pa=lambda x: int(x.astype(str).isin(["Pass", "Distinction"]).sum())).reset_index()
    s = _all_scores(); ms = s.groupby("module_code").pct.agg(["mean", "count"])
    out = []
    for _, r in g.iterrows():
        mm = ms.loc[r.module_code] if r.module_code in ms.index else None
        n = int(r.n)
        out.append(dict(code=r.module_code, title=r.title, n=n,
            pass_any_pct=r1(r.pa / n * 100) if n >= C.N_SMALL else None,
            fail_pct=r1(r.fail / n * 100) if n >= C.N_SMALL else None,
            withdrawn_pct=r1(r.wd / n * 100) if n >= C.N_SMALL else None,
            mean_score=None if mm is None or mm["count"] < C.N_SMALL else r1(mm["mean"]),
            n_scores=None if mm is None else int(mm["count"]),
            watch=bool(n >= C.N_SMALL and r.fail / n * 100 > C.FAIL_WATCH_PCT)))
    return sorted(out, key=lambda x: (-x["pass_any_pct"] if x["pass_any_pct"] is not None else 999, x["code"]))


def module_detail(code):
    """One module: offerings, outcomes, score histogram, term trend."""
    mods = T("modules"); r = mods[mods.module_code == code]
    if r.empty: return None
    title = r.iloc[0].title
    e = _enr_module_term(); em = e[e.module_code == code]
    done = em[em.final_result.notna()]
    res = done.final_result.value_counts().to_dict()
    s = _all_scores(); sm = s[s.module_code == code]
    per_term = sm.groupby("term_id").pct.agg(["mean", "count"]).reset_index() \
        .rename(columns={"mean": "avg", "count": "n"})
    terms = T("terms")[["term_id", "term_name", "start_date"]]
    per_term = per_term.merge(terms, on="term_id").sort_values("start_date")
    by_term = []
    for (tid, tname), g in done.groupby(["term_id", "term_name"]).final_result:
        rr = g.value_counts().to_dict()
        fin = sum(rr.values())
        by_term.append(dict(term_id=tid, term=tname, n=fin,
            pass_pct=r1((rr.get("Pass", 0) + rr.get("Distinction", 0)) / fin * 100) if fin else None,
            withdrawn_pct=r1(rr.get("Withdrawn", 0) / fin * 100) if fin else None,
            results={k: int(v) for k, v in rr.items()}))
    by_term.sort(key=lambda x: x["term_id"])
    return dict(code=code, title=title,
        n_enrollments=int(len(done)), results={k: int(v) for k, v in res.items()},
        pass_any_pct=r1((res.get("Pass", 0) + res.get("Distinction", 0)) / sum(res.values()) * 100) if res else None,
        mean_score=r1(sm.pct.mean()), hist=_hist(sm.pct), n_scores=int(len(sm)),
        missing=int(T("submissions").score.isna().sum() and sm.pct.isna().count() or 0),
        by_term=by_term,
        score_trend=[dict(term=x["term_name"], avg=x["avg"], n=int(x["n"])) for _, x in per_term.iterrows()])


def equity():
    """The socioeconomic fairness set: outcomes by IMD band, completed terms."""
    e = _enr_module_term()
    done = e[~e.cur & e.final_result.notna()].copy()
    done = done.merge(T("students")[["student_id", "imd_band"]], on="student_id", how="left")
    done["band"] = pd.to_numeric(done.imd_band, errors="coerce")
    done = done[done.band.notna()]
    done["band"] = done.band.astype(int)
    done["pass_any"] = done.final_result.astype(str).isin(["Pass", "Distinction"])
    done["withdrawn"] = done.final_result.astype(str) == "Withdrawn"
    per_band = done.groupby("band").agg(n=("pass_any", "size"),
        pass_any=("pass_any", "mean"), withdrawn=("withdrawn", "mean")).reset_index()
    per_band["pass_any_pct"] = (per_band.pass_any * 100).round(2)
    per_band["withdrawn_pct"] = (per_band.withdrawn * 100).round(2)
    # pooled decile groups and the chi-square-style association strength
    done["grp"] = done.band.map(lambda b: "1-3" if b <= 3 else "4-7" if b <= 7 else "8-10")
    pooled = done.groupby("grp").pass_any.agg(["mean", "count"]).reset_index()
    gap = None; v = None
    if set(["1-3", "8-10"]).issubset(set(pooled.grp)):
        hi = pooled[pooled.grp == "8-10"].iloc[0]; lo = pooled[pooled.grp == "1-3"].iloc[0]
        gap = r1(hi["mean"] * 100 - lo["mean"] * 100)
        # Cramér's V for the 2x3 table (pass_any x band group)
        tab = done.groupby(["grp", "pass_any"]).size().unstack(fill_value=0)
        n = int(tab.values.sum())
        chi2 = 0.0
        for gi in tab.index:
            for ci in tab.columns:
                obs = tab.loc[gi, ci]
                exp = tab.loc[gi].sum() * tab[ci].sum() / n
                chi2 += (obs - exp) ** 2 / exp
        k = min(tab.shape) - 1
        v = round((chi2 / (n * k)) ** 0.5, 3) if n and k else None
    return dict(definition="pass-any rate (pass + distinction) by IMD band, completed terms",
        per_band=[dict(band=int(r.band), n=int(r.n), pass_any_pct=r.pass_any_pct,
                       withdrawn_pct=r.withdrawn_pct) for _, r in per_band.iterrows()],
        gap=dict(gap_pp=gap, cramers_v=v,
                 bands_hi_n=int(pooled[pooled.grp == "8-10"]["count"].sum()) if len(pooled) else None,
                 bands_lo_n=int(pooled[pooled.grp == "1-3"]["count"].sum()) if len(pooled) else None),
        watch_pp=C.GAP_WATCH_PP, mnar_pct=r1(_mnar_count()[0] / _mnar_count()[1] * 100))


def trends():
    """Term-over-term: outcomes, attendance, engagement, quitting."""
    e = _enr_module_term(); s = _all_scores()
    lec = T("lectures").merge(T("course_offerings")[["offering_id", "term_id"]],
                              on="offering_id")
    att = T("attendance")
    a = att.merge(lec[["lecture_id", "term_id"]], on="lecture_id") \
           .assign(s=lambda x: x.status.astype(str).str.lower())
    att_term = a.groupby("term_id").s.apply(lambda x: (~x.eq("absent")).mean() * 100).round(2)
    ck = _act_by_term()
    terms = T("terms").sort_values("start_date")
    by_week_dw = e[e.final_result.astype(str) == "Withdrawn"].copy()
    span = (pd.to_datetime(by_week_dw.unregistered_on) - pd.to_datetime(by_week_dw.start_date)).dt.days / 7 + 1
    by_week_dw["w"] = pd.to_numeric(span, errors="coerce").clip(1, 12)
    by_week_dw = by_week_dw.dropna(subset=["w"])
    dw = by_week_dw.assign(w=by_week_dw.w.astype(float)).groupby("w").size()
    out = []
    for _, t in terms.iterrows():
        res = e[(e.term_id == t.term_id) & e.final_result.notna()].final_result.value_counts().to_dict()
        mix = _outcome_mix(res)
        out.append(dict(term_id=t.term_id, term=t.term_name,
            pass_pct=mix["pass_pct"], distinction_pct=r1(res.get("Distinction", 0) / mix["n"] * 100) if mix["n"] else None,
            fail_pct=mix["fail_pct"], withdrawn_pct=mix["withdrawn_pct"],
            attendance_rate=r1(att_term.get(t.term_id)) if t.term_id in att_term.index else None,
            mean_clicks_per_record=r1(ck.loc[t.term_id, "total"] / max(ck.loc[t.term_id, "rows"], 1)) if t.term_id in ck.index else None))
    return dict(definition="term-over-term view, completed terms plus the live 2026A snapshot",
        by_term=out,
        drop_weeks=[dict(week=int(w), withdrawn=int(n)) for w, n in dw.sort_index().items()],
        mnar_pct=r1(_mnar_count()[0] / _mnar_count()[1] * 100),
        note="2026A is the live term frozen at week 8 — its outcome mix is partial by design.")
