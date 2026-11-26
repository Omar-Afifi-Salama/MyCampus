"""Loads cleaned CSVs (ids forced to text) and builds the JSON the dashboard needs."""
from functools import lru_cache
import pandas as pd
from . import config as C
from .grades import standing

@lru_cache(maxsize=None)
def T(name):
    df = pd.read_csv(C.DATA_DIR / f"{name}.csv", low_memory=False)
    for c in df.columns:
        if c.endswith("_id") or c == "module_code":
            df[c] = df[c].astype(str).str.strip()
    return df

def _bool(s): return s.astype(str).str.lower().isin(["true", "1", "yes"])

def student(sid):
    s = T("students"); r = s[s.student_id == sid]
    if r.empty: return None
    row = r.iloc[0]
    return {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in row.items()}

def enrolled(sid):
    """One row per course the student took, with module, term and instructor info."""
    e = T("enrollments"); e = e[e.student_id == sid]
    e = (e.merge(T("course_offerings"), on="offering_id")
          .merge(T("modules")[["module_code", "title", "credit_points"]], on="module_code")
          .merge(T("terms")[["term_id", "term_name", "start_date", "is_current"]], on="term_id"))
    ins = T("instructors").copy()
    ins["instructor"] = ins["full_name"] if "full_name" in ins else ins["first_name"] + " " + ins["last_name"]
    e = e.merge(ins[["instructor_id", "instructor"]], on="instructor_id", how="left")
    e["current"] = _bool(e["is_current"])
    return e

def graded_table(sid, offs):
    """Every assessment of the student's offerings with the student's own submission (if any)."""
    a = T("assessments"); a = a[a.offering_id.isin(offs)]
    s = T("submissions"); s = s[s.student_id == sid][["assessment_id", "score", "submitted_on"]]
    return a.merge(s, on="assessment_id", how="left")

def attendance_by_offering(sid, offs):
    lec = T("lectures"); lec = lec[lec.offering_id.isin(offs) & (lec.week <= C.CURRENT_WEEK)]
    att = T("attendance"); att = att[(att.student_id == sid) & att.lecture_id.isin(lec.lecture_id)]
    att = att.merge(lec[["lecture_id", "offering_id"]], on="lecture_id")
    att["absent"] = att.status.astype(str).str.lower().eq("absent")
    return (att.groupby("offering_id").absent.mean() * 100).round(1).to_dict()

def courses(sid):
    e = enrolled(sid)
    if e.empty: return []
    g = graded_table(sid, set(e.offering_id)); out = []
    for _, r in e.iterrows():
        m = g[g.offering_id == r.offering_id]
        _, gw, st = standing(zip(m.score, m.max_score, m.weight_pct))
        out.append(dict(offering_id=r.offering_id, code=r.module_code, title=r.title, term_id=r.term_id,
                        term_name=r.term_name, current=bool(r.current), instructor=r.instructor,
                        final_result=None if pd.isna(r.final_result) else r.final_result,
                        standing=None if st is None else round(st, 1), graded_weight=gw))
    return sorted(out, key=lambda c: (not c["current"], c["term_id"]))

def home(sid):
    e = enrolled(sid); cur = e[e.current & e.unregistered_on.isna()]
    alerts, cw = [], C.CURRENT_WEEK
    if not cur.empty:
        offs = set(cur.offering_id); g = graded_table(sid, offs); ab = attendance_by_offering(sid, offs)
        for _, r in cur.iterrows():
            m = g[g.offering_id == r.offering_id]; name = f"{r.module_code} {r.title}"
            _, _, st = standing(zip(m.score, m.max_score, m.weight_pct))
            if st is not None and st < C.RISK_PCT:
                alerts.append(dict(level="danger", kind="At risk", course=name,
                                   text=f"Your standing is {st:.1f}%, below the {C.RISK_PCT}% safe line."))
            a = ab.get(r.offering_id)
            if a is not None and a >= C.ABS_WARN:
                red = a >= C.ABS_RED
                alerts.append(dict(level="danger" if red else "warn", kind="Attendance", course=name,
                    text=f"You missed {a:.0f}% of sessions." + (" The instructor may bar you from the final exam." if red else f" At {C.ABS_RED}% you can lose final-exam eligibility.")))
            for _, x in m[m.submitted_on.isna()].iterrows():
                d = (x.week_due - cw) * 7
                if x.week_due < cw:
                    alerts.append(dict(level="danger", kind="Overdue", course=name, text=f"{x.assessment_type} {x['item_no']} (week {x.week_due}, {x.weight_pct:g}%) has no submission."))
                elif d <= 14:
                    alerts.append(dict(level="warn" if d <= 7 else "info", kind="Due within 7 days" if d <= 7 else "Due within 14 days",
                        course=name, text=f"{x.assessment_type} {x['item_no']} due in week {x.week_due}, worth {x.weight_pct:g}%."))
    w = T("wellbeing"); w = w[w.student_id == sid].sort_values("date").tail(14)
    if not w.empty:
        if w.sleep_hours.mean() < C.SLEEP_BAND[0]: alerts.append(dict(level="warn", kind="Wellbeing", course="", text=f"You averaged {w.sleep_hours.mean():.1f} h of sleep over your last 14 diary days."))
        if w.stress_level.median() >= 4: alerts.append(dict(level="warn", kind="Wellbeing", course="", text="Your stress has been high lately."))
        if w.mood.median() <= 2: alerts.append(dict(level="warn", kind="Wellbeing", course="", text="Your mood has been low lately."))
    order = {"danger": 0, "warn": 1, "info": 2}
    alerts.sort(key=lambda a: order[a["level"]])
    passed = e[e.final_result.astype(str).isin(["Pass", "Distinction"])]
    return dict(alerts=alerts, week=cw, credits_done=int(passed.credit_points.sum()),
                in_progress=[f"{r.module_code} {r.title}" for _, r in cur.iterrows()])

# ---------------- stage 2: course dashboard, wellbeing, status ----------------
import numpy as np

def nz(v):
    if v is None or (isinstance(v, float) and v != v): return None
    return v.item() if hasattr(v, "item") else v

@lru_cache(maxsize=64)
def class_table(oid):
    """Every graded submission of one offering (all students) with pct and weighted points."""
    a = T("assessments"); a = a[a.offering_id == oid]
    s = T("submissions"); s = s[s.assessment_id.isin(a.assessment_id)]
    s = s.merge(a[["assessment_id", "max_score", "weight_pct"]], on="assessment_id").dropna(subset=["score"])
    s["pct"] = s.score / s.max_score * 100; s["e"] = s.pct * s.weight_pct / 100
    return s

def class_standings(oid):
    g = class_table(oid).groupby("student_id").agg(e=("e", "sum"), w=("weight_pct", "sum"))
    return (g.e / g.w * 100) if len(g) else pd.Series(dtype=float)

def _hist(v):
    return np.histogram(np.clip(np.asarray(v, dtype=float), 0, 100), bins=range(0, 101, 10))[0].tolist()

def course_detail(sid, oid):
    e = enrolled(sid); r = e[e.offering_id == oid]
    if r.empty: return None
    r = r.iloc[0]; cur = bool(r.current); cw = C.CURRENT_WEEK if cur else 99
    a = T("assessments"); a = a[a.offering_id == oid].copy()
    a["atype"] = a.assessment_type.astype(str).str.lower(); a = a.sort_values(["week_due", "item_no"])
    s = T("submissions"); s = s[s.student_id == sid][["assessment_id", "score", "submitted_on"]]
    m = a.merge(s, on="assessment_id", how="left"); cls = class_table(oid); items = []
    for _, x in m.iterrows():
        cv = cls[cls.assessment_id == x.assessment_id].pct
        pct = None if pd.isna(x.score) else round(x.score / x.max_score * 100, 1)
        st = "graded" if pct is not None else "submitted" if pd.notna(x.submitted_on) else "missing" if x.week_due < cw else "pending"
        items.append(dict(id=x.assessment_id, type=x.atype, no=nz(x.item_no), weight=nz(x.weight_pct), week=nz(x.week_due),
            score=nz(x.score), max=nz(x.max_score), pct=pct, status=st,
            class_mean=None if cv.empty else round(cv.mean(), 1), class_median=None if cv.empty else round(cv.median(), 1),
            hist=_hist(cv) if len(cv) else [0] * 10))
    _, gw, st = standing(zip(m.score, m.max_score, m.weight_pct))
    sts = class_standings(oid)
    pctile = None if st is None or sts.empty else round(float((sts < st).mean() * 100))
    done = lambda t: sum(1 for i in items if i["type"] == t and i["status"] in ("graded", "submitted"))
    tot = lambda t: sum(1 for i in items if i["type"] == t)
    lec = T("lectures"); lec = lec[lec.offering_id == oid]
    att = T("attendance"); att = att[(att.student_id == sid) & att.lecture_id.isin(lec[lec.week <= cw].lecture_id)]
    att = att.merge(lec[["lecture_id", "week"]], on="lecture_id"); att["status"] = att.status.astype(str).str.lower()
    weekly = {int(k): round(v, 1) for k, v in att.groupby("week").status.apply(lambda x: (x == "absent").mean() * 100).items()}
    off = T("course_offerings"); terms = T("terms")[["term_id", "term_name", "start_date"]]
    prev = off[(off.module_code == r.module_code) & (off.offering_id != oid)].merge(terms, on="term_id")
    prev = prev[prev.start_date < r.start_date].sort_values("start_date"); en = T("enrollments"); previous = []
    for _, p in prev.iterrows():
        sp = class_standings(p.offering_id)
        previous.append(dict(term=p.term_name, avg=None if sp.empty else round(float(sp.mean()), 1),
            results=en[en.offering_id == p.offering_id].final_result.dropna().value_counts().to_dict()))
    nxt = lec[lec.week > cw].sort_values(["week", "date"]).head(3)
    return dict(title=r.title, code=r.module_code, term=r.term_name, instructor=nz(r.instructor), current=cur, week=cw if cur else None,
        items=items, earned=round((st or 0) * gw / 100, 2), graded_weight=gw, total_weight=float(a.weight_pct.sum()),
        standing=None if st is None else round(st, 1), percentile=pctile,
        class_hist=_hist(sts) if len(sts) else [0] * 10, class_avg=None if sts.empty else round(float(sts.mean()), 1),
        quizzes=[done("quiz"), tot("quiz")], assignments=[done("assignment"), tot("assignment")],
        attendance=dict(weekly=weekly, absent_pct=round(float((att.status == "absent").mean() * 100), 1) if len(att) else None,
                        late=int((att.status == "late").sum()), sessions=len(att)),
        previous=previous, next_sessions=[dict(week=nz(x.week), date=str(x.date), type=nz(x.session_type)) for _, x in nxt.iterrows()],
        warn=C.ABS_WARN, red=C.ABS_RED)

def wellbeing(sid):
    w = T("wellbeing"); w = w[w.student_id == sid].sort_values("date")
    return dict(dates=w.date.astype(str).tolist(), sleep=[nz(v) for v in w.sleep_hours], active=[nz(v) for v in w.active_minutes],
                stress=[nz(v) for v in w.stress_level], mood=[nz(v) for v in w.mood], band=C.SLEEP_BAND, active_target=C.ACTIVE_TARGET)

def status(sid):
    s = student(sid); e = enrolled(sid)
    passed = e[e.final_result.astype(str).isin(["Pass", "Distinction"])]; cur = e[e.current & e.unregistered_on.isna()]
    done, prog = int(passed.credit_points.sum()), int(cur.credit_points.sum())
    fails = int((e.final_result.astype(str) == "Fail").sum()); cy = s.get("cohort_year")
    if cy is None: grad = (None, "")
    else:
        base = int(cy) + C.PROGRAM_YEARS
        if fails > 6: grad = (f"Spring {base + 1}", f"+1 year: you have failed {fails} courses (more than 6).")
        elif fails > 3: grad = (f"Autumn {base}", f"+1 semester: you have failed {fails} courses (more than 3).")
        else: grad = (f"Spring {base}", f"Standard {C.PROGRAM_YEARS} years ({fails} failed course{'s' if fails != 1 else ''}).")
    return dict(credits_done=done, credits_progress=prog, credits_left=max(C.TOTAL_CREDITS - done - prog, 0), total=C.TOTAL_CREDITS,
        term=None if cur.empty else cur.iloc[0].term_name, week=C.CURRENT_WEEK, program=s.get("program"), cohort=s.get("cohort_year"),
        graduation=grad[0], grad_note=grad[1], program_years=C.PROGRAM_YEARS,
        results={k: int(v) for k, v in e.final_result.dropna().value_counts().items()},
        history=[dict(term=r.term_name, code=r.module_code, title=r.title, credits=nz(r.credit_points), result=nz(r.final_result)) for _, r in e.sort_values("start_date").iterrows()])

# ---------------- instructor side ----------------
def r1(v): return None if v is None or v != v else round(float(v), 1)

def instructor(iid):
    t = T("instructors"); r = t[t.instructor_id == iid]
    if r.empty: return None
    x = r.iloc[0]; name = x["full_name"] if "full_name" in t else f"{x['first_name']} {x['last_name']}"
    return dict(instructor_id=iid, name=name, department=nz(x.get("department")))

def owns(iid, oid):
    o = T("course_offerings"); return not o[(o.offering_id == oid) & (o.instructor_id == iid)].empty

def _offerings(o):
    return (o.merge(T("modules")[["module_code", "title"]], on="module_code")
             .merge(T("terms")[["term_id", "term_name", "start_date", "is_current"]], on="term_id"))

def _mine(iid):
    co = T("course_offerings"); o = _offerings(co[co.instructor_id == iid])
    o["cur"] = o.is_current.astype(str).str.lower().isin(["true", "1"]); return o

def _active(oid):
    e = T("enrollments"); e = e[e.offering_id == oid]; return e, e[e.unregistered_on.isna()]

def _stats(g):
    if len(g) == 0: return None
    q = g.quantile([.25, .75])
    return dict(n=int(len(g)), mean=r1(g.mean()), median=r1(g.median()), sd=r1(g.std()), min=r1(g.min()), q1=r1(q[.25]), q3=r1(q[.75]), max=r1(g.max()))

@lru_cache(maxsize=None)
def activity_totals():
    """Total platform clicks per (offering, student). activity.csv is large, so it is read once."""
    df = pd.read_csv(C.DATA_DIR / "activity.csv", usecols=["offering_id", "student_id", "clicks"], dtype={"offering_id": str, "student_id": str})
    return df.groupby(["offering_id", "student_id"]).clicks.sum()

def instructor_courses(iid):
    out = []
    for _, r in _mine(iid).iterrows():
        _, act = _active(r.offering_id); sts = class_standings(r.offering_id); sts = sts[sts.index.isin(act.student_id)]
        out.append(dict(offering_id=r.offering_id, code=r.module_code, title=r.title, term_id=r.term_id, term_name=r.term_name, current=bool(r.cur),
                        students=len(act), avg=None if sts.empty else r1(sts.mean()), at_risk=int((sts < C.RISK_PCT).sum()) if r.cur else 0))
    return out

@lru_cache(maxsize=64)
def instructor_course(iid, oid):
    co = T("course_offerings"); r = _offerings(co[co.offering_id == oid]).iloc[0]
    cur = str(r.is_current).lower() in ("true", "1"); cw = C.CURRENT_WEEK if cur else 99
    enr, act = _active(oid); ids = set(act.student_id)
    a = T("assessments"); a = a[a.offering_id == oid].copy(); a["atype"] = a.assessment_type.astype(str).str.lower()
    a = a.sort_values(["week_due", "item_no"]); cls = class_table(oid); cls = cls[cls.student_id.isin(ids)]
    sub = T("submissions"); sub = sub[sub.assessment_id.isin(a.assessment_id) & sub.student_id.isin(ids)]
    start = pd.to_datetime(r.start_date); items = []
    for _, x in a.iterrows():
        s = sub[sub.assessment_id == x.assessment_id]; g = cls[cls.assessment_id == x.assessment_id].pct
        due = start + pd.to_timedelta(int(x.week_due) * 7 - 1, unit="D"); d = pd.to_datetime(s.submitted_on, errors="coerce")
        items.append(dict(id=x.assessment_id, type=x.atype, no=nz(x.item_no), weight=nz(x.weight_pct), week=nz(x.week_due),
            done=len(g) > 0, graded=len(g), submitted=len(s), on_time=int((d <= due).sum()), late=int((d > due).sum()),
            missing=max(len(ids) - len(s), 0) if x.week_due <= cw else None, stats=_stats(g), hist=_hist(g) if len(g) else [0] * 10, below50=int((g < 50).sum())))
    gg = cls.groupby("student_id").agg(e=("e", "sum"), w=("weight_pct", "sum")); st = gg.e / gg.w * 100
    # attendance per student and per session
    lec = T("lectures"); lec = lec[(lec.offering_id == oid) & (lec.week <= cw)]
    att = T("attendance"); att = att[att.lecture_id.isin(lec.lecture_id) & att.student_id.isin(ids)].assign(s=lambda x: x.status.astype(str).str.lower())
    ab = (att.assign(a=att.s.eq("absent")).groupby("student_id").a.mean() * 100).round(1)
    ct = att.groupby(["lecture_id", "s"]).size().unstack(fill_value=0); sessions = []
    for _, l in lec.sort_values(["week", "date"]).iterrows():
        if l.lecture_id in ct.index:
            row = ct.loc[l.lecture_id]; p_, l_, a_ = int(row.get("present", 0)), int(row.get("late", 0)), int(row.get("absent", 0))
            sessions.append(dict(week=nz(l.week), date=str(l.date), type=nz(l.session_type), present=p_, late=l_, absent=a_, total=p_ + l_ + a_))
    # missing work and recent drops
    due_ids = set(a[a.week_due <= cw].assessment_id); got = sub[sub.assessment_id.isin(due_ids)].groupby("student_id").size()
    mm = cls.merge(a[["assessment_id", "week_due", "item_no"]], on="assessment_id").sort_values(["week_due", "item_no"]); drop = {}
    for sid, g in mm.groupby("student_id"):
        v = g.pct.tolist(); drop[sid] = len(v) >= 2 and v[-1] < v[-2] - 10
    last = sub.assign(d=pd.to_datetime(sub.submitted_on, errors="coerce")).groupby("student_id").d.max()
    stu = T("students").set_index("student_id"); cnt = cls.groupby("student_id").size(); roster = []
    for sid in sorted(ids):
        s_ = None if sid not in st.index else r1(st[sid]); a_ = None if sid not in ab.index else float(ab[sid])
        miss = max(len(due_ids) - int(got.get(sid, 0)), 0); why = []; sc = 0
        if s_ is not None and s_ < C.RISK_PCT: why.append(f"standing {s_}%"); sc += 3 if s_ < 50 else 2
        if a_ is not None and a_ >= C.ABS_WARN: why.append(f"{a_:.0f}% absent"); sc += 3 if a_ >= C.ABS_RED else 1
        if miss >= 2: why.append(f"{miss} items not submitted"); sc += 1
        if drop.get(sid): why.append("recent drop in scores"); sc += 1
        nm = f"{stu.loc[sid].first_name} {stu.loc[sid].last_name}" if sid in stu.index else sid
        roster.append(dict(id=sid, name=nm, standing=s_, absence=a_, done=int(cnt.get(sid, 0)), missing=miss, score=sc,
            level="High" if sc >= 4 else "Medium" if sc >= 2 else "Watch" if sc else "",
            last=None if sid not in last.index or pd.isna(last[sid]) else str(last[sid].date()), risk=why))
    mc = r.module_code
    off = _offerings(co[(co.module_code == mc) & (co.offering_id != oid)]); prev = []
    for _, p in off[off.start_date < r.start_date].sort_values("start_date").iterrows():
        sp = class_standings(p.offering_id); prev.append(dict(term=p.term_name, avg=None if sp.empty else r1(sp.mean()), yours=bool(p.instructor_id == iid)))
    try: ck = activity_totals().loc[oid]
    except KeyError: ck = pd.Series(dtype=float)
    clicks = [[int(ck[s]), r1(st[s])] for s in ids if s in ck.index and s in st.index]
    return dict(title=r.title, code=mc, term=r.term_name, current=cur, week=cw if cur else None, active=len(ids), withdrawn=len(enr) - len(ids),
        items=items, total_weight=float(a.weight_pct.sum()), graded_weight=float(sum(i["weight"] for i in items if i["done"])),
        roster=roster, previous=prev, class_hist=_hist(st) if len(st) else [0] * 10, class_stats=_stats(st), sessions=sessions, clicks=clicks,
        risk=C.RISK_PCT, warn=C.ABS_WARN, red=C.ABS_RED)

def instructor_home(iid):
    o = _mine(iid); enr = T("enrollments"); mine = enr[enr.offering_id.isin(o.offering_id)]; cur = o[o.cur]
    now = mine[mine.offering_id.isin(cur.offering_id) & mine.unregistered_on.isna()].student_id.nunique()
    risk, absent, tasks, cw = [], [], [], C.CURRENT_WEEK
    for _, r in cur.iterrows():
        d = instructor_course(iid, r.offering_id); nm = f"{r.module_code} {r.title}"
        lo = sorted([s for s in d["roster"] if s["standing"] is not None and s["standing"] < C.RISK_PCT], key=lambda s: s["standing"])
        if lo: risk.append(dict(course=nm, offering_id=r.offering_id, count=len(lo), students=[f"{s['name']} ({s['standing']}%)" for s in lo[:5]]))
        ha = [s for s in d["roster"] if s["absence"] is not None and s["absence"] >= C.ABS_RED]
        if ha: absent.append(dict(course=nm, offering_id=r.offering_id, count=len(ha), students=[f"{s['name']} ({s['absence']:.0f}%)" for s in ha[:5]]))
        for i in d["items"]:
            lbl = f"{i['type'].title()} {i['no'] or ''}".strip()
            if i["week"] < cw and i["graded"] == 0:
                tasks.append(dict(kind="Upload grades", course=nm, offering_id=r.offering_id, week=i["week"], text=f"{lbl} was due in week {i['week']} but no grades are recorded."))
            elif cw <= i["week"] <= cw + 1 and not i["done"]:
                tasks.append(dict(kind="Due in the next 7 days", course=nm, offering_id=r.offering_id, week=i["week"], text=f"{lbl} is due in week {i['week']} ({i['weight']:g}% of the grade). Make sure it is published."))
    tasks.sort(key=lambda t: (t["kind"] != "Upload grades", t["week"]))
    return dict(risk_pct=C.RISK_PCT, abs_red=C.ABS_RED, week=cw, teaching_now=int(now), total_taught=int(mine.student_id.nunique()), risk=risk, absent=absent, tasks=tasks,
                courses=instructor_courses(iid))

def instructor_attention(iid):
    rows, follow, cw = [], [], C.CURRENT_WEEK
    for _, r in _mine(iid).query("cur").iterrows():
        d = instructor_course(iid, r.offering_id); nm = f"{r.module_code} {r.title}"
        for s in d["roster"]:
            if s["risk"]: rows.append(dict(student=s["name"], id=s["id"], course=nm, offering_id=r.offering_id, standing=s["standing"], absence=s["absence"],
                                           missing=s["missing"], reasons=s["risk"], score=s["score"], level=s["level"]))
        for i in d["items"]:
            if i["week"] <= cw and (i["graded"] == 0 or (i["missing"] or 0) >= 0.2 * max(d["active"], 1)):
                follow.append(dict(course=nm, offering_id=r.offering_id, text=f"{i['type'].title()} {i['no'] or ''} (week {i['week']}): " + ("no grades recorded." if i["graded"] == 0 else f"{i['missing']} of {d['active']} students did not submit.")))
    rows.sort(key=lambda x: -x["score"]); return dict(students=rows, follow=follow)

def instructor_history(iid):
    enr = T("enrollments"); out = []
    for _, r in _mine(iid).iterrows():
        e = enr[enr.offering_id == r.offering_id]; act = e[e.unregistered_on.isna()]
        sts = class_standings(r.offering_id); sts = sts[sts.index.isin(act.student_id)]
        res = e.final_result.dropna().value_counts().to_dict(); fin = sum(res.values())
        out.append(dict(term_id=r.term_id, term=r.term_name, code=r.module_code, title=r.title, students=len(act), enrolled=len(e),
            avg=None if sts.empty else r1(sts.mean()), results=res,
            pass_rate=r1((res.get("Pass", 0) + res.get("Distinction", 0)) / fin * 100) if fin else None,
            withdrawn_rate=r1(res.get("Withdrawn", 0) / len(e) * 100) if fin and len(e) else None))
    terms = []
    for tid in sorted({x["term_id"] for x in out}):
        L = [x for x in out if x["term_id"] == tid]; w = [x for x in L if x["avg"] is not None]; res = {}
        for x in L:
            for k, v in x["results"].items(): res[k] = res.get(k, 0) + v
        fin = sum(res.values()); n = sum(x["enrolled"] for x in L)
        terms.append(dict(term_id=tid, term=L[0]["term"], courses=len(L), students=sum(x["students"] for x in L),
            avg=r1(sum(x["avg"] * x["students"] for x in w) / max(sum(x["students"] for x in w), 1)) if w else None, results=res,
            pass_rate=r1((res.get("Pass", 0) + res.get("Distinction", 0)) / fin * 100) if fin else None,
            withdrawn_rate=r1(res.get("Withdrawn", 0) / n * 100) if fin and n else None))
    return dict(terms=terms, courses=sorted(out, key=lambda x: (x["term_id"], x["code"])))

def instructor_student(iid, oid, sid):
    """One student as seen by the instructor who teaches offering `oid` (caller checks ownership)."""
    e = enrolled(sid); cur = e[e.offering_id == oid]
    if cur.empty: return None
    s = student(sid); start = cur.iloc[0].start_date
    prev = e[(e.instructor_id == iid) & (e.offering_id != oid) & (e.start_date < start)].sort_values("start_date"); rows = []
    for _, r in prev.iterrows():
        sp = class_standings(r.offering_id)
        rows.append(dict(term=r.term_name, code=r.module_code, title=r.title, result=nz(r.final_result), standing=r1(sp.get(sid)) if sid in sp.index else None))
    return dict(profile={k: s.get(k) for k in ["first_name", "last_name", "student_id", "program", "cohort_year", "prior_gpa"]},
                detail=course_detail(sid, oid), previous=rows)
