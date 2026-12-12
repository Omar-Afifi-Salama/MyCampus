#!/usr/bin/env python3
"""dashboard_data.py — precompute the dashboard's API into static JSON.

The React app (dashboard/) is fully client-side and deploys as static files;
this script replaces the Flask backend: it recomputes every endpoint response
from the cleaned layer (data/cleaned/, stdlib + duckdb, no pandas) and writes
one JSON file per entity into dashboard/public/data/.

  students/index.json    students/index/<sid>.json   (2,000 files)
  offerings/<oid>.json   class-level stats + roster   (200 files)
  instructors/index.json instructors/<iid>.json       (80 files)
  college.json           modules/<code>.json          (40 files)

Deterministic: same cleaned layer -> byte-identical output.
Run:  python3 dashboard_data.py
"""
import json
import math
import os

import duckdb

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "cleaned")
OUT = os.path.join(ROOT, "dashboard", "public", "data")

CURRENT_WEEK = 8
RISK_PCT = 60
ABS_WARN, ABS_RED = 20, 25
SLEEP_BAND = (7, 9)
ACTIVE_TARGET = 30
PROGRAM_YEARS = 4
# Real fail rates with the widened ability spread run ~1-7% per module, so the
# watch line sits at 6%: it flags the genuinely hard modules (about 7 of 40)
# without turning the whole league table orange. (The original 15% was
# unreachable when the campus fail rate was 0.4%.)
FAIL_WATCH_PCT = 6.0
GAP_WATCH_PP = 5
N_SMALL = 30
PASS_LINE = 50            # the Phase 4 manual's pass line for standings
LETTERS = [(85, "A"), (70, "B"), (55, "C"), (40, "D"), (0, "F")]


def letter_of(pct):
    """Letter grade from a percentage (config scale: A>=85, B>=70, C>=55, D>=40)."""
    if pct is None:
        return None
    for cut, l in LETTERS:
        if pct >= cut:
            return l
    return "F"

v = lambda t: f"read_csv_auto('{_csv_path(t)}', header=true)"


def _csv_path(t):
    """Prefer the plain .csv; fall back to the committed .csv.gz (identical data)."""
    p = os.path.join(DATA, t + ".csv")
    if not os.path.exists(p):
        p = os.path.join(DATA, t + ".csv.gz")
    return p

db = duckdb.connect()
for tbl in ("students", "enrollments", "course_offerings", "terms", "lectures",
            "attendance", "assessments", "submissions", "activity",
            "wellbeing", "modules", "instructors"):
    db.execute(f"CREATE OR REPLACE TABLE {tbl} AS SELECT * FROM {v(tbl)}")

NAMES = lambda t: db.execute(f"SELECT * FROM {t}")


def w(x, nd=2):
    if x is None:
        return None
    x = float(x)
    return None if x != x else round(x, nd)


def nz(x):
    if x is None or (isinstance(x, float) and x != x):
        return None
    return x


def jdump(obj, rel):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, separators=(",", ":"), allow_nan=False, default=str)


# ---------------------------------------------------------------- shared tables

db.execute(f"""
CREATE OR REPLACE TEMP TABLE offer_meta AS
SELECT o.offering_id, o.module_code, o.term_id, t.term_name, t.start_date,
       try_cast(t.is_current AS BOOLEAN) AS is_current,
       m.title, m.department,
       -- COM120 has a NULL credit_points in the source data; 15 is the modal
       -- credit value (10/15/20), chosen deliberately instead of silently 0.
       COALESCE(try_cast(m.credit_points AS INT), 15) AS credits,
       i.instructor_id,
       i.first_name || ' ' || i.last_name AS instructor
FROM course_offerings o
JOIN terms t USING(term_id)
JOIN modules m USING(module_code)
LEFT JOIN instructors i USING(instructor_id)
""")

# graded submissions with weight/max, per offering+student
db.execute(f"""
CREATE OR REPLACE TEMP TABLE graded AS
SELECT s.assessment_id, s.student_id, a.offering_id, s.score,
       try_cast(a.max_score AS DOUBLE) AS max_score,
       try_cast(a.weight_pct AS DOUBLE) AS weight,
       try_cast(a.week_due AS INT) AS week_due,
       a.assessment_type,
       (s.score / try_cast(a.max_score AS DOUBLE)) * 100 AS pct,
       s.score / try_cast(a.max_score AS DOUBLE) * try_cast(a.weight_pct AS DOUBLE) AS pts
FROM submissions s JOIN assessments a USING(assessment_id)
WHERE s.score IS NOT NULL
""")

db.execute(f"""
CREATE OR REPLACE TEMP TABLE standings AS
SELECT offering_id, student_id, SUM(pts) AS earned, SUM(weight) AS graded_w,
       SUM(pts) / NULLIF(SUM(weight), 0) * 100 AS standing
FROM graded GROUP BY 1, 2
""")

# standings for students who stayed enrolled: withdrawn students only ever
# have partial standings, and folding them into ranks/class stats produced
# ranks like "#262 out of 255 students". One cohort everywhere.
db.execute(f"""
CREATE OR REPLACE TEMP TABLE active_std AS
SELECT s.* FROM standings s
JOIN enrollments e ON e.offering_id = s.offering_id AND e.student_id = s.student_id
WHERE e.unregistered_on IS NULL
""")

# ---------------------------------------------------------------- offerings

def emit_offerings():
    meta = NAMES("offer_meta")
    meta_by = {r[0]: r for r in meta.fetchall()}
    cls = NAMES("graded").fetchall()
    items_def = NAMES("assessments").fetchall()
    lec = NAMES("lectures").fetchall()
    att = NAMES("attendance").fetchall()
    enr = NAMES("enrollments").fetchall()
    stu = {r[0]: (r[1], r[2]) for r in NAMES("students").execute(
        "SELECT student_id, first_name, last_name FROM students").fetchall()}

    lec_by_off = {}
    for lid, off, wk, date, stype in lec:
        lec_by_off.setdefault(off, []).append((lid, int(wk), date, stype))
    att_by_lec = {}
    for _aid, lid, sid, status in att:
        att_by_lec.setdefault(lid, []).append((sid, status))
    enr_by_off = {}
    for _eid, sid, off, reg, unreg, res in enr:
        enr_by_off.setdefault(off, []).append((sid, res, unreg))
    items_by_off = {}
    for aid, off, atype, no, wp, wd, mx in items_def:
        items_by_off.setdefault(off, []).append((aid, atype, no, wp, wd, mx))
    graded_by_off = {}
    for aid, sid, off, score, mx, wp, wd, atype, pct, pts in cls:
        graded_by_off.setdefault(off, []).append((aid, sid, score, mx, wp, wd, atype, pct, pts))
    std_by_off = {}
    for off, sid, earned, gw, standing in db.execute(
            "SELECT * FROM active_std").fetchall():
        std_by_off.setdefault(off, {})[sid] = (earned, gw, standing)
    # every submission (marked or not) per offering+item, for real missing counts
    subs_by_item = {}
    for aid, sid in db.execute("""
            SELECT a.assessment_id, s.student_id FROM submissions s
            JOIN assessments a USING(assessment_id)""").fetchall():
        subs_by_item.setdefault(aid, set()).add(sid)

    for off, mrow in meta_by.items():
        (oid, mc, tid, tname, start, is_cur, title, dept, credits, iid, iname) = mrow
        cw = CURRENT_WEEK if is_cur else 99
        enr_rows = enr_by_off.get(off, [])
        active = [sid for sid, res, unreg in enr_rows if unreg is None]
        active_set = set(active)
        withdrawn = len(enr_rows) - len(active)
        std = std_by_off.get(off, {})
        st_vals = [st for st in std.values()]
        graded_rows = graded_by_off.get(off, [])
        by_item = {}
        for aid, sid, score, mx, wp, wd, atype, pct, pts in graded_rows:
            by_item.setdefault(aid, []).append((sid, score, mx, wp, wd, atype, pct, pts))
        start_d = start
        # roster: personal standings/absence for active students
        ab = {}
        for lid, wk, date, stype in lec_by_off.get(off, []):
            if wk <= cw:
                for sid, status in att_by_lec.get(lid, []):
                    d = ab.setdefault(sid, [0, 0])
                    d[0] += 1
                    d[1] += 1 if status == "absent" else 0
        roster = []
        rank_rows = sorted(std.items(), key=lambda kv: -(kv[1][2] or 0))
        rank_of = {sid: i + 1 for i, (sid, _v) in enumerate(rank_rows)}
        for sid in sorted(active):
            e_, gw_, st_ = std.get(sid, (None, None, None))
            a_ = ab.get(sid)
            absence = round(a_[1] / a_[0] * 100, 1) if a_ and a_[0] else None
            nm = stu.get(sid, (sid, ""))
            srow = std.get(sid)
            roster.append(dict(id=sid, name=f"{nm[0]} {nm[1]}",
                standing=None if not srow else w(srow[2], 1),
                graded_w=None if not srow else w(srow[1], 1),
                rank=rank_of.get(sid),
                letter=letter_of(w(st_, 1)) if srow else None,
                absence=absence))
        # per-item class stats (+ per-student scores for the manual's
        # assessment tabs and the sortable student x assessment matrix)
        # by_item rows are (sid, score, mx, wp, wd, atype, pct, pts)
        items = []
        for aid, atype, no, wp, wd, mx in sorted(items_by_off.get(off, []), key=lambda x: (x[4], x[2] or 0)):
            rows_ = by_item.get(aid, [])
            pcts = sorted(r_[6] for r_ in rows_)
            n = len(pcts)
            # submissions (marked or unmarked) from students still enrolled
            sub_active = len([s_ for s_ in subs_by_item.get(aid, ()) if s_ in active_set])
            stat = None
            if n:
                mean = sum(pcts) / n
                med = pcts[n // 2] if n % 2 else (pcts[n // 2 - 1] + pcts[n // 2]) / 2
                sd = math.sqrt(sum((x - mean) ** 2 for x in pcts) / (n - 1)) if n > 1 else None
                hist = [0] * 10
                for p_ in pcts:
                    hist[min(9, max(0, int(p_ // 10)))] += 1
                q = pcts[n // 4] if n >= 4 else pcts[0]
                q3 = pcts[(3 * n) // 4] if n >= 4 else pcts[-1]
                stat = dict(n=n, mean=w(mean, 1), median=w(med, 1), sd=w(sd, 1),
                            q1=w(q, 1), q3=w(q3, 1), min=w(pcts[0], 1), max=w(pcts[-1], 1),
                            variance=w(sd * sd, 2) if sd is not None else None,
                            avg_pts=w(sum(r_[1] for r_ in rows_) / n, 1))
            scores_map = {r_[0]: w(r_[6], 1) for r_ in rows_}
            raw_scores = {r_[0]: w(r_[1], 1) for r_ in rows_}
            items.append(dict(id=aid, type=atype, no=nz(no), weight=w(wp, 1), week=wd,
                max_pts=w(mx, 1), done=wd <= cw, graded=n, submitted=sub_active,
                # a real "did not submit": enrolled students with no submission row
                # at all (an unmarked submission is still a submission, not a miss)
                missing=max(len(active) - sub_active, 0) if wd <= cw else None,
                stats=stat,
                hist=hist if n else [0] * 10,
                below50=sum(1 for p in pcts if p < 50),
                scores=scores_map, raw=raw_scores))
        sessions = []
        for lid, wk, date, stype in sorted(lec_by_off.get(off, []), key=lambda x: (x[1], x[2])):
            if wk > cw:
                continue
            rows_ = att_by_lec.get(lid, [])
            # "present" = on-time only; late is its own band. The instructor
            # chart stacks present + late + absent, so present must exclude
            # late or late students are counted twice (stack > 100%).
            p_ = sum(1 for _, st in rows_ if st == "present")
            l_ = sum(1 for _, st in rows_ if st == "late")
            a_ = sum(1 for _, st in rows_ if st == "absent")
            sessions.append(dict(week=wk, date=date, type=stype, present=p_, late=l_,
                                 absent=a_, total=len(rows_)))
        prev = db.execute("""
            SELECT o2.offering_id, t2.term_name, m2.module_code FROM course_offerings o1
            JOIN course_offerings o2 ON o2.module_code = o1.module_code AND o2.offering_id != o1.offering_id
            JOIN terms t2 ON o2.term_id = t2.term_id AND t2.start_date <
              (SELECT start_date FROM terms WHERE term_id = o1.term_id)
            JOIN modules m2 ON o2.module_code = m2.module_code
            WHERE o1.offering_id = ? ORDER BY t2.start_date
        """, [off]).fetchall()
        previous = []
        for poff, pt, pmc in prev:
            ps = std_by_off.get(poff, {})
            vals = [x[2] for x in ps.values()]
            previous.append(dict(offering_id=poff, term=pt, module=pmc,
                avg=w(sum(vals) / len(vals), 1) if vals else None,
                results=db.execute(
                    "SELECT final_result, COUNT(*) FROM enrollments WHERE offering_id = ? "
                    "AND final_result IS NOT NULL GROUP BY 1", [poff]).fetchall()))
        st_mean_raw = sum(x[2] for x in st_vals) / len(st_vals) if st_vals else None
        st_mean = w(st_mean_raw, 4) if st_vals else None
        st_sd = w(math.sqrt(sum((x[2] - st_mean_raw) ** 2 for x in st_vals) / (len(st_vals) - 1)), 1) if st_vals and len(st_vals) > 1 else None
        st_sorted = sorted(x[2] for x in st_vals)
        st_med = (st_sorted[len(st_sorted) // 2] if len(st_sorted) % 2
                  else (st_sorted[len(st_sorted) // 2 - 1] + st_sorted[len(st_sorted) // 2]) / 2) if st_sorted else None
        jdump(dict(offering_id=oid, module_code=mc, title=title, term_id=tid, term=tname,
            department=dept, credits=credits, instructor_id=iid, instructor=iname,
            is_current=is_cur, week=CURRENT_WEEK if is_cur else None,
            active=len(active), withdrawn=withdrawn,
            # last bucket is inclusive of 100 (a standing of exactly 100 must count)
            class_hist=([sum(1 for x in st_vals if min(9, max(0, int((x[2] or 0) // 10))) == b)
                         for b in range(10)] if st_vals else [0] * 10),
            class_stats=(dict(n=len(st_vals),
                mean=w(st_mean, 1) if st_vals else None,
                median=w(st_med, 1) if st_vals else None,
                sd=st_sd,
                min=w(min((x[2] for x in st_vals), default=None), 1) if st_vals else None,
                max=w(max((x[2] for x in st_vals), default=None), 1) if st_vals else None,
                pass50_pct=w(100.0 * sum(1 for x in st_vals if (x[2] or 0) >= PASS_LINE)
                             / len(st_vals), 1) if st_vals else None,
                below50_pct=w(100.0 * sum(1 for x in st_vals if (x[2] or 0) < PASS_LINE)
                              / len(st_vals), 1) if st_vals else None,
                # weights already sum to 100; the extra x100 made this 10000/6000
                graded_pct=w(sum(i["weight"] for i in items if i["done"]), 1),
                pending=len(items) - sum(1 for i in items if i["done"]),
                letters=[sum(1 for x in st_vals if letter_of(w(x[2], 1)) == l) for _, l in LETTERS],
                letter_labels=[l for _, l in LETTERS],
                risk=RISK_PCT, warn=ABS_WARN, red=ABS_RED)),
            items=items, sessions=sessions, roster=roster, previous=previous), f"offerings/{oid}.json")


# ---------------------------------------------------------------- students

def emit_students():
    stu_rows = db.execute("""
        SELECT student_id, first_name, last_name, gender, cohort_year, program,
               try_cast(imd_band AS INT) AS imd_band, region, campus_resident,
               try_cast(commute_minutes AS INT) AS commute_minutes,
               try_cast(prior_gpa AS DOUBLE) AS prior_gpa
        FROM students ORDER BY student_id
    """).fetchall()
    index = []
    enr_all = {}
    for eid, sid, off, reg, unreg, res in db.execute(
            "SELECT enrollment_id, student_id, offering_id, registered_on, unregistered_on, "
            "final_result FROM enrollments").fetchall():
        enr_all.setdefault(sid, []).append((off, res, unreg))
    graded_by_sid = {}
    for aid, sid, off, score, mx, wp, wd, atype, pct, pts in db.execute(
            "SELECT * FROM graded").fetchall():
        graded_by_sid.setdefault(sid, []).append((aid, off, score, mx, wp, wd, atype, pct, pts))
    std_by_sid = {}
    for off, sid, earned, gw, standing in db.execute("SELECT * FROM standings").fetchall():
        std_by_sid.setdefault(sid, {})[off] = (earned, gw, standing)
    wb_by_sid = {}
    for sid, date, sh, st, mo, am in db.execute("""
            SELECT student_id, date, try_cast(sleep_hours AS DOUBLE), try_cast(stress_level AS INT),
                   try_cast(mood AS INT), try_cast(active_minutes AS DOUBLE)
            FROM wellbeing ORDER BY student_id, date""").fetchall():
        wb_by_sid.setdefault(sid, []).append((date, sh, st, mo, am))
    meta = NAMES("offer_meta").execute("SELECT * FROM offer_meta").fetchall()
    meta_by = {r[0]: r for r in meta}
    cw = CURRENT_WEEK

    for (sid, fn, ln, gender, cy, program, imd, region, resident, commute, gpa) in stu_rows:
        my_enr = enr_all.get(sid, [])
        my_graded = graded_by_sid.get(sid, [])
        my_std = std_by_sid.get(sid, {})
        profile = dict(student_id=sid, first_name=fn, last_name=ln, gender=gender,
            cohort_year=cy, program=program, imd_band=imd, region=region,
            campus_resident=resident, commute_minutes=commute, prior_gpa=gpa)
        courses, alerts, details = [], [], []
        passed_credits = 0
        results_tally = {}
        in_prog = []
        for off, res, unreg in my_enr:
            m = meta_by[off]
            is_cur = bool(m[5])
            row = std_by_sid.get(off) or my_std.get(off)
            standing = w(row[2], 1) if row else None
            graded_w = w(row[1], 1) if row else 0
            courses.append(dict(offering_id=off, code=m[1], title=m[6], term_id=m[2],
                term_name=m[3], current=is_cur, instructor=m[10],
                # a current-term drop has no final result yet but is not "in progress"
                final_result=(res if res else ("Withdrawn" if unreg else None)),
                standing=standing, graded_weight=graded_w))
            if res:
                results_tally[res] = results_tally.get(res, 0) + 1
                if res in ("Pass", "Distinction"):
                    passed_credits += m[8] or 0
            elif not unreg:
                in_prog.append(f"{m[1]} {m[6]}")
            # personal absence for this offering
            lec = db.execute(f"""
                SELECT l.lecture_id, l.week, a.status FROM lectures l
                JOIN attendance a USING(lecture_id)
                WHERE l.offering_id = ? AND a.student_id = ? AND l.week <= ?
            """, [off, sid, cw if is_cur else 99]).fetchall()
            n_sess = len(lec)
            n_abs = sum(1 for _, _, st in lec if st == "absent")
            n_late = sum(1 for _, _, st in lec if st == "late")
            absent_pct = round(n_abs / n_sess * 100, 1) if n_sess else None
            if res is None and not unreg and standing is not None and standing < RISK_PCT:
                alerts.append(dict(level="danger", kind="At risk", course=f"{m[1]} {m[6]}",
                    text=f"Your standing is {standing}%, below the {RISK_PCT}% safe line."))
            if res is None and not unreg and absent_pct is not None and absent_pct >= ABS_WARN:
                red = absent_pct >= ABS_RED
                alerts.append(dict(level="danger" if red else "warn", kind="Attendance",
                    course=f"{m[1]} {m[6]}",
                    text=f"You missed {absent_pct:.0f}% of sessions." + (
                        " The instructor may bar you from the final exam." if red else
                        f" At {ABS_RED}% you can lose final-exam eligibility.")))
            # course detail: personal items + class stats live in offerings/<oid>.json
            my_items = [(aid, score, mx, wp, wd, atype, pct) for
                        (aid, o2, score, mx, wp, wd, atype, pct, pts) in my_graded if o2 == off]
            weekly = {}
            for _, wk, st in lec:
                d = weekly.setdefault(wk, [0, 0])
                d[0] += 1
                d[1] += 1 if st == "absent" else 0
            details.append(dict(offering_id=off, attendance=dict(
                weekly={str(k): w(v[1] / v[0] * 100, 1) for k, v in sorted(weekly.items())},
                absent_pct=absent_pct, late=n_late, sessions=n_sess)))
        wb = wb_by_sid.get(sid)
        wellbeing = None
        if wb:
            wellbeing = dict(dates=[x[0] for x in wb],
                sleep=[x[1] for x in wb], active=[x[4] for x in wb],
                stress=[x[2] for x in wb], mood=[x[3] for x in wb],
                band=list(SLEEP_BAND), active_target=ACTIVE_TARGET)
        scores = {aid: dict(score=nz(score), max=nz(mx), pct=w(pct, 1))
                  for (aid, o2, score, mx, wp, wd, atype, pct, pts) in my_graded}
        # total credits = this student's actual curriculum (sum over all their
        # enrollments), not a hardcoded program constant: real curricula sum to
        # 205-340 credits, so "progress toward 480" understated progress ~1.8x.
        # Failed/withdrawn credits stay in "remaining" (still needed to graduate).
        total_credits = sum((meta_by[o][8] or 0) for o, _r, _u in my_enr)
        prog_credits = sum((meta_by[o][8] or 0) for o, res, unreg in my_enr
                           if res is None and unreg is None)
        cy_i = int(cy) if cy is not None else None
        fails = results_tally.get("Fail", 0)
        if cy_i is None:
            grad = (None, "")
        else:
            base = cy_i + PROGRAM_YEARS
            if fails > 6:
                grad = (f"Spring {base + 1}", f"+1 year: you have failed {fails} courses (more than 6).")
            elif fails > 3:
                grad = (f"Autumn {base}", f"+1 semester: you have failed {fails} courses (more than 3).")
            else:
                grad = (f"Spring {base}", f"Standard {PROGRAM_YEARS} years ({fails} failed course{'s' if fails != 1 else ''}).")
        jdump(dict(profile=profile, week=cw,
            home=dict(alerts=alerts, credits_done=passed_credits, in_progress=in_prog),
            courses=courses, status=dict(credits_done=passed_credits,
                credits_progress=prog_credits, credits_left=max(total_credits - passed_credits - prog_credits, 0),
                total=total_credits, term=next((meta_by[o][3] for o, r_, u_ in my_enr if r_ is None and u_ is None), None),
                week=cw, program=program, cohort=cy, graduation=grad[0], grad_note=grad[1],
                results=results_tally,
                history=[dict(term=c["term_name"], code=c["code"], title=c["title"],
                              result=c["final_result"]) for c in reversed(courses)]),
            wellbeing=wellbeing, scores=scores, course_detail=details), f"students/index/{sid}.json")
        index.append(dict(id=sid, name=f"{fn} {ln}"))
    jdump(index, "students/index.json")


# ---------------------------------------------------------------- instructors

def emit_instructors():
    idx = []
    ins_rows = db.execute("""
        SELECT i.instructor_id, i.first_name || ' ' || i.last_name,
               i.department FROM instructors i ORDER BY i.instructor_id
    """).fetchall()
    off_by_iid = {}
    for off, mc, tid, tname, start, is_cur, title, dept, credits, iid, iname in db.execute(
            "SELECT * FROM offer_meta").fetchall():
        off_by_iid.setdefault(iid, []).append((off, mc, tid, tname, is_cur, title))
    for iid, name, dept in ins_rows:
        idx.append(dict(id=iid, name=name, department=dept))
        courses = off_by_iid.get(iid, [])
        jdump(dict(instructor_id=iid, name=name, department=dept,
            courses=[dict(offering_id=o, module_code=mc, term_id=t, term_name=tn,
                          is_current=c, title=ti) for o, mc, t, tn, c, ti in courses]),
            f"instructors/index/{iid}.json")
    jdump(idx, "instructors/index.json")


# ---------------------------------------------------------------- college

def emit_college():
    # campus home tiles
    n_now, n_off = db.execute("""
        SELECT COUNT(DISTINCT student_id), COUNT(DISTINCT offering_id) FROM enrollments
        WHERE offering_id IN (SELECT offering_id FROM offer_meta WHERE is_current)
          AND unregistered_on IS NULL""").fetchone()
    mix = dict(db.execute("""
        SELECT final_result, COUNT(*) FROM enrollments
        WHERE final_result IS NOT NULL GROUP BY 1""").fetchall())
    fin = sum(mix.values())
    pass_any = (mix.get("Pass", 0) + mix.get("Distinction", 0)) / fin * 100
    wd_pct = mix.get("Withdrawn", 0) / fin * 100
    att_rate = db.execute("""
        SELECT 100.0 * SUM(CASE WHEN status IN ('present','late') THEN 1 ELSE 0 END) / COUNT(*)
        FROM attendance""").fetchone()[0]
    mnar, subs = db.execute("""
        SELECT SUM(CASE WHEN score IS NULL THEN 1 ELSE 0 END), COUNT(*) FROM submissions""").fetchone()
    # module fail watch
    watch_rows = db.execute(f"""
        SELECT m.module_code, m.title, COUNT(*) AS n,
               SUM(CASE WHEN e.final_result = 'Fail' THEN 1 ELSE 0 END) AS f
        FROM enrollments e JOIN offer_meta m USING(offering_id)
        WHERE e.final_result IS NOT NULL GROUP BY 1, 2
        HAVING COUNT(*) >= {N_SMALL} AND 100.0 * f / COUNT(*) > {FAIL_WATCH_PCT}
        ORDER BY f DESC""").fetchall()
    watch = [dict(code=c, title=t, fail_pct=w(f / n * 100, 1), n=int(n)) for c, t, n, f in watch_rows]
    alerts = [dict(level="warn", kind="Module watch",
                   text=f"{c_} {t_}: {w(f_ / n_ * 100, 1)}% failed over {n_} enrollments.")
              for c_, t_, n_, f_ in watch_rows[:4]]
    # equity gap
    eq_rows = db.execute("""
        WITH done AS (SELECT e.final_result, try_cast(s.imd_band AS INT) AS band
                      FROM enrollments e JOIN students s USING(student_id)
                      WHERE e.final_result IS NOT NULL AND band IS NOT NULL)
        SELECT CASE WHEN band <= 3 THEN '1-3' WHEN band <= 7 THEN '4-7' ELSE '8-10' END AS grp,
               COUNT(*), AVG(CASE WHEN final_result IN ('Pass','Distinction') THEN 1.0 ELSE 0.0 END)
        FROM done GROUP BY 1""").fetchall()
    gmap = {g: (n, p) for g, n, p in eq_rows}
    gap_pp = w((gmap["8-10"][1] - gmap["1-3"][1]) * 100, 1)
    alerts.append(dict(level="info" if abs(gap_pp) <= GAP_WATCH_PP else "warn", kind="Equity",
        text=f"IMD gap {gap_pp} pp (bands 8-10 vs 1-3). Watch line: {GAP_WATCH_PP} pp."))
    alerts.append(dict(level="info", kind="Data quality",
        text=f"{w(mnar / subs * 100, 1)}% of submission scores are missing (mostly low ones), so every "
             f"average on these screens runs high. Reading-week clicks for ART230 (2024B) are a flagged "
             f"anomaly, preserved on purpose. COM120's credit points are NULL in the source data and "
             f"counted as 15 (the modal value)."))
    home = dict(week=CURRENT_WEEK, students_now=n_now, courses_now=n_off,
        pass_pct=w(pass_any, 1), withdrawn_pct=w(wd_pct, 1),
        attendance_rate=w(att_rate, 1), missing_pct=w(mnar / subs * 100, 1),
        n_submissions=subs, results={k: int(x) for k, x in mix.items()},
        module_watch=watch, alerts=alerts, fail_watch_pct=FAIL_WATCH_PCT)
    # modules table — fetchall() IMMEDIATELY (db.execute returns the connection;
    # any later execute replaces the pending result set with an empty one)
    mod_rows = db.execute(f"""
        SELECT m.module_code, m.title, COUNT(*) AS n,
               SUM(CASE WHEN e.final_result IN ('Pass','Distinction') THEN 1 ELSE 0 END) AS pa,
               SUM(CASE WHEN e.final_result = 'Fail' THEN 1 ELSE 0 END) AS f,
               SUM(CASE WHEN e.final_result = 'Withdrawn' THEN 1 ELSE 0 END) AS wd
        FROM enrollments e JOIN offer_meta m USING(offering_id)
        WHERE e.final_result IS NOT NULL GROUP BY 1, 2 ORDER BY 1""").fetchall()
    avg_by_mod = dict(db.execute("""
        SELECT o.module_code, AVG(g.pct) FROM graded g JOIN assessments a USING(assessment_id)
        JOIN course_offerings o ON g.offering_id = o.offering_id GROUP BY 1""").fetchall())
    modules = []
    for mc, title, n, pa, f_, wd_ in mod_rows:
        n_i = int(n)
        modules.append(dict(code=mc, title=title, n=n_i,
            pass_any_pct=w(pa / n_i * 100, 1) if n_i >= N_SMALL else None,
            fail_pct=w(f_ / n_i * 100, 1) if n_i >= N_SMALL else None,
            withdrawn_pct=w(wd_ / n_i * 100, 1) if n_i >= N_SMALL else None,
            mean_score=w(avg_by_mod.get(mc), 1),
            watch=bool(n_i >= N_SMALL and f_ / n_i * 100 > FAIL_WATCH_PCT)))
    # equity per band
    per_band = db.execute("""
        WITH done AS (SELECT e.final_result, try_cast(s.imd_band AS INT) AS band
                      FROM enrollments e JOIN students s USING(student_id)
                      WHERE e.final_result IS NOT NULL AND band IS NOT NULL)
        SELECT band, COUNT(*), AVG(CASE WHEN final_result IN ('Pass','Distinction') THEN 1.0 ELSE 0.0 END),
               AVG(CASE WHEN final_result = 'Withdrawn' THEN 1.0 ELSE 0.0 END) FROM done GROUP BY 1 ORDER BY 1""").fetchall()
    equity = dict(definition="pass-any rate (pass + distinction) by IMD band, completed terms",
        per_band=[dict(band=int(b), n=int(n), pass_any_pct=w(p * 100, 2),
                       withdrawn_pct=w(w2 * 100, 2)) for b, n, p, w2 in per_band],
        gap=dict(gap_pp=gap_pp, watch_pp=GAP_WATCH_PP,
                 bands_hi_n=gmap["8-10"][0], bands_lo_n=gmap["1-3"][0]),
        mnar_pct=w(mnar / subs * 100, 1))
    # trends
    trend_rows = db.execute("""
        SELECT t.term_id, t.term_name, t.start_date,
               SUM(CASE WHEN e.final_result IN ('Pass','Distinction') THEN 1 ELSE 0 END),
               SUM(CASE WHEN e.final_result = 'Distinction' THEN 1 ELSE 0 END),
               SUM(CASE WHEN e.final_result = 'Fail' THEN 1 ELSE 0 END),
               SUM(CASE WHEN e.final_result = 'Withdrawn' THEN 1 ELSE 0 END),
               COUNT(CASE WHEN e.final_result IS NOT NULL THEN 1 END)
        FROM terms t LEFT JOIN offer_meta m ON m.term_id = t.term_id
        LEFT JOIN enrollments e ON e.offering_id = m.offering_id
        GROUP BY 1, 2, 3 ORDER BY 3""").fetchall()
    att_term = dict(db.execute("""
        SELECT t.term_id, 100.0 * SUM(CASE WHEN a.status IN ('present','late') THEN 1 ELSE 0 END) / COUNT(*)
        FROM attendance a JOIN lectures l USING(lecture_id)
        JOIN course_offerings o USING(offering_id) JOIN terms t ON o.term_id = t.term_id
        GROUP BY 1""").fetchall())
    clk_term = dict(db.execute("""
        SELECT t.term_id, AVG(try_cast(a.clicks AS DOUBLE)) FROM activity a
        JOIN course_offerings o USING(offering_id) JOIN terms t ON o.term_id = t.term_id
        GROUP BY 1""").fetchall())
    is_cur_map = dict(db.execute("SELECT term_id, is_current FROM terms").fetchall())
    by_term = []
    for tid, tname, start, pa, dist, f_, wd_, fin_n in trend_rows:
        fin_n = fin_n or 0
        by_term.append(dict(term_id=tid, term=tname,
            pass_pct=w(pa / fin_n * 100, 1) if fin_n else None,
            distinction_pct=w(dist / fin_n * 100, 1) if fin_n else None,
            fail_pct=w(f_ / fin_n * 100, 1) if fin_n else None,
            withdrawn_pct=w(wd_ / fin_n * 100, 1) if fin_n else None,
            attendance_rate=w(att_term.get(tid), 1),
            mean_clicks_per_record=w(clk_term.get(tid), 1)))
    dw_rows = db.execute("""
        SELECT CAST(least(12, greatest(1, FLOOR(DATEDIFF('day', t.start_date, e.unregistered_on) / 7.0) + 1)) AS INT) AS wk,
               COUNT(*) FROM enrollments e JOIN offer_meta m USING(offering_id)
        JOIN terms t ON m.term_id = t.term_id
        WHERE e.final_result = 'Withdrawn' AND e.unregistered_on IS NOT NULL AND NOT t.is_current
        GROUP BY 1 ORDER BY 1""")
    dw = {int(wk): int(n) for wk, n in dw_rows.fetchall()}
    trends = dict(definition="term-over-term view, completed terms plus the live 2026A snapshot",
        by_term=by_term,
        drop_weeks=[dict(week=w_, withdrawn=dw.get(w_, 0)) for w_ in range(1, 13)],
        mnar_pct=w(mnar / subs * 100, 1),
        note="2026A is the live term frozen at week 8 — its outcome mix is partial by design.")
    jdump(dict(home=home, modules=modules, equity=equity, trends=trends), "college.json")

    # module details
    for mc, title, in db.execute("SELECT module_code, title FROM modules ORDER BY 1").fetchall():
        res = dict(db.execute("""
            SELECT e.final_result, COUNT(*) FROM enrollments e
            JOIN course_offerings o USING(offering_id) WHERE o.module_code = ?
            AND e.final_result IS NOT NULL GROUP BY 1""", [mc]).fetchall())
        srow = db.execute("""
            SELECT AVG(g.pct), COUNT(*) FROM graded g
            JOIN course_offerings o USING(offering_id) WHERE o.module_code = ?""", [mc]).fetchone()
        hist = db.execute("""
            SELECT CAST(least(9, greatest(0, FLOOR((g.pct) / 10))) AS INT) AS b, COUNT(*)
            FROM graded g JOIN course_offerings o USING(offering_id)
            WHERE o.module_code = ? GROUP BY 1 ORDER BY 1""", [mc]).fetchall()
        hvec = [0] * 10
        for b, n in hist:
            hvec[b] = int(n)
        per_term = db.execute("""
            SELECT t.term_name, AVG(g.pct) AS avg, COUNT(*) AS n FROM graded g
            JOIN course_offerings o USING(offering_id) JOIN terms t ON o.term_id = t.term_id
            WHERE o.module_code = ? GROUP BY 1 ORDER BY 1""", [mc]).fetchall()
        fin = sum(res.values()) or 1
        jdump(dict(code=mc, title=title, n_enrollments=fin,
            results={k: int(x) for k, x in res.items()},
            pass_any_pct=w((res.get("Pass", 0) + res.get("Distinction", 0)) / fin * 100, 1),
            mean_score=w(srow[0], 1), n_scores=int(srow[1]), hist=hvec,
            score_trend=[dict(term=t_, avg=w(a_, 1), n=int(n_)) for t_, a_, n_ in per_term]),
            f"modules/{mc}.json")




# ---------------------------------------------------------------- phase 4 extras

def _stats(vals):
    n = len(vals)
    if not n:
        return None
    m = sum(vals) / n
    med = sorted(vals)[n // 2] if n % 2 else (sorted(vals)[n // 2 - 1] + sorted(vals)[n // 2]) / 2
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1)) if n > 1 else None
    return dict(n=n, mean=w(m, 1), median=w(med, 1), sd=w(sd, 1),
                min=w(min(vals), 1), max=w(max(vals), 1))


def _quartile_counts(vals):
    """Counts per quartile, TOP first: index 0 = highest quartile."""
    s = sorted(vals)
    n = len(s)
    return [sum(1 for i, x in enumerate(s) if min(3, int(i * 4 / n)) == q)
            for q in range(4)][::-1] if n else [0, 0, 0, 0]


def emit_phase4_extras():
    """The Phase IV manual's extra aggregates: letters, quartiles, course
    comparison, box stats, spread, category performance, attention counts
    (no names), workload by week, and the instructor performance table."""
    st = db.execute("""
        SELECT o.offering_id, o.module_code, o.term_name, o.is_current,
               m.student_id, m.standing FROM active_std m
        JOIN offer_meta o USING(offering_id) WHERE m.standing IS NOT NULL
    """).fetchall()
    vals = [row[5] for row in st]
    letters = [sum(1 for x in vals if letter_of(w(x, 1)) == l) for _, l in LETTERS]
    letter_labels = [l for _, l in LETTERS]
    quartiles = _quartile_counts(vals)
    spread = _stats(vals)
    below50_share = w(100.0 * sum(1 for x in vals if x < PASS_LINE) / len(vals), 1) if vals else None

    by_off = {}
    for off, mc, tname, is_cur, sid, standing in st:
        by_off.setdefault(off, []).append(standing)
    meta = {r[0]: r for r in db.execute(
        "SELECT offering_id, module_code, title, term_name, is_current, credits, instructor_id FROM offer_meta").fetchall()}
    total_w = {r[0]: r[1] for r in db.execute(
        "SELECT offering_id, SUM(try_cast(weight_pct AS DOUBLE)) FROM assessments GROUP BY 1").fetchall()}
    graded_w = {r[0]: r[1] for r in db.execute(
        "SELECT offering_id, SUM(weight) FROM (SELECT DISTINCT offering_id, assessment_id, weight FROM graded) GROUP BY 1").fetchall()}
    pending_items = {r[0]: r[1] for r in db.execute("""
        SELECT o.offering_id, COUNT(*) FROM assessments a
        JOIN course_offerings o ON a.offering_id = o.offering_id
        JOIN terms t ON o.term_id = t.term_id
        WHERE try_cast(a.week_due AS INT) > (CASE WHEN try_cast(t.is_current AS BOOLEAN)
              THEN 8 ELSE 99 END) GROUP BY 1""").fetchall()}
    comp, box = [], []
    for off, mrow in meta.items():
        mc, title, tname, is_cur, credits, iid = mrow[1], mrow[2], mrow[3], mrow[4], mrow[5], mrow[6]
        offs = by_off.get(off, [])
        if len(offs) < 3:
            continue
        s = _stats(offs)
        graded_pct = w(100.0 * (graded_w.get(off, 0) or 0) / (total_w.get(off, 1) or 1), 1)
        comp.append(dict(offering_id=off, code=mc, title=title, term=tname, students=len(offs),
            instructor_id=meta[off][6] if off in meta else None,
            avg=s["mean"], median=s["median"], sd=s["sd"],
            pass50=w(100.0 * sum(1 for x in offs if x >= PASS_LINE) / len(offs), 1),
            below50=w(100.0 * sum(1 for x in offs if x < PASS_LINE) / len(offs), 1),
            graded_pct=graded_pct, pending=int(pending_items.get(off, 0) or 0)))
        box.append(dict(offering=off, code=mc, term=tname, n=len(offs),
            min=s["min"], q1=w(sorted(offs)[len(offs) // 4], 1), med=s["median"],
            q3=w(sorted(offs)[(3 * len(offs)) // 4], 1), max=s["max"]))
    comp.sort(key=lambda x: (-x["students"], x["code"]))

    cat_rows = db.execute("""
        SELECT assessment_type, COUNT(*), AVG(pct) FROM graded GROUP BY 1 ORDER BY 1""").fetchall()
    cat_med = dict(db.execute(
        "SELECT assessment_type, median(pct) FROM graded GROUP BY 1").fetchall())
    cat_perf = [dict(category=cat, n=int(n), mean=w(m, 1), median=w(cat_med.get(cat), 1))
                for cat, n, m in cat_rows]

    att_rows = db.execute(f"""
        SELECT o.module_code, o.title, COUNT(*) AS n,
               SUM(CASE WHEN m.standing < {PASS_LINE} THEN 1 ELSE 0 END) AS b50,
               SUM(CASE WHEN m.standing < 25 THEN 1 ELSE 0 END) AS b25
        FROM active_std m JOIN offer_meta o USING(offering_id)
        WHERE o.is_current AND m.standing IS NOT NULL
        GROUP BY 1, 2 ORDER BY 1""").fetchall()
    attention = [dict(code=mc, title=t, students=int(n), below50=int(b50), below25=int(b25))
                 for mc, t, n, b50, b25 in att_rows]

    wl_rows = db.execute("""
        SELECT try_cast(a.week_due AS INT) AS wk, SUM(try_cast(a.weight_pct AS DOUBLE)) AS wsum
        FROM assessments a JOIN course_offerings o ON a.offering_id = o.offering_id
        WHERE o.term_id = (SELECT term_id FROM terms WHERE try_cast(is_current AS BOOLEAN))
        GROUP BY 1 ORDER BY 1""").fetchall()
    workload = [dict(week=int(wk), weight=w(ws, 1)) for wk, ws in wl_rows]

    ins_meta = {r[0]: (r[1], r[2]) for r in db.execute(
        "SELECT instructor_id, first_name || ' ' || last_name, department FROM instructors").fetchall()}
    offs_by_i = {}
    for off, mrow in meta.items():
        offs_by_i.setdefault(mrow[6], []).append((off, mrow[1], mrow[3], mrow[4]))
    st_by_i = {}
    for off, mc, tname, is_cur, sid, standing in st:
        st_by_i.setdefault(meta[off][6], []).append(standing)
    cat_by_i = {}
    for iid, atype, n, wsum in db.execute("""
        SELECT i.instructor_id, a.assessment_type, COUNT(*),
               SUM(try_cast(a.weight_pct AS DOUBLE)) FROM assessments a
        JOIN course_offerings o ON a.offering_id = o.offering_id
        JOIN instructors i ON o.instructor_id = i.instructor_id
        GROUP BY 1, 2""").fetchall():
        cat_by_i.setdefault(iid, {})[atype] = (int(n), w(wsum, 1))
    ins_perf = []
    for iid, (name, dept) in ins_meta.items():
        offs = offs_by_i.get(iid, [])
        standings = st_by_i.get(iid, [])
        if not offs and not standings:
            continue
        s = _stats(standings) if len(standings) >= 2 else None
        tw = sum(total_w.get(o, 0) or 0 for o, _, _, _ in offs)
        gw = sum(graded_w.get(o, 0) or 0 for o, _, _, _ in offs)
        balance = {}
        for cat in ("quiz", "assignment", "midterm", "final_exam"):
            n_, ws_ = cat_by_i.get(iid, {}).get(cat, (0, 0))
            balance[cat] = dict(items=n_, weight=w(ws_, 1))
        ins_perf.append(dict(instructor_id=iid, name=name, department=dept,
            courses=len(offs), students=len(standings),
            avg=w(sum(standings) / len(standings), 1) if standings else None,
            pass50=w(100.0 * sum(1 for x in standings if x >= PASS_LINE) / len(standings), 1) if standings else None,
            below50=w(100.0 * sum(1 for x in standings if x < PASS_LINE) / len(standings), 1) if standings else None,
            sd=s["sd"] if s else None,
            graded_pct=w(100.0 * gw / tw, 1) if tw else None,
            pending=int(sum(pending_items.get(o, 0) or 0 for o, _, _, _ in offs)),
            balance=balance))
    ins_perf.sort(key=lambda x: (-(x["students"] or 0), x["name"]))

    path = os.path.join(OUT, "college.json")
    c = json.load(open(path))
    c["below50_share"] = below50_share
    c["letters"] = dict(hist=letters, labels=letter_labels)
    c["quartiles"] = dict(counts=quartiles, labels=["Top 25%", "Upper-middle", "Lower-middle", "Bottom 25%"])
    c["spread"] = spread
    c["course_comparison"] = comp
    c["course_box"] = box
    c["category_perf"] = cat_perf
    c["attention"] = attention
    c["workload"] = workload
    c["instructors"] = ins_perf
    c["college_avg"] = w(sum(vals) / len(vals), 1) if vals else None
    c["pass_line"] = PASS_LINE
    jdump(c, "college.json")
    print("phase4 extras: %d course rows, %d instructor rows" % (len(comp), len(ins_perf)))



# ---------------------------------------------------------------- course materials

def _lorem_pdf(path, title, n_pages=3):
    """Minimal multi-page PDF with lorem-ipsum text (raw PDF syntax, no deps)."""
    import textwrap
    lorem = ("Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod "
             "tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, "
             "quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo "
             "consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse "
             "cillum dolore eu fugiat nulla pariatur. ")
    paras = []
    for p in range(n_pages):
        body = "\n".join(textwrap.wrap((lorem * 3) + f"\n\nSection {p + 1}: course reading notes and key takeaways.", width=88))
        paras.append(body)
    objs = []
    def add(s):
        objs.append(s)
        return len(objs)
    font_obj = add("<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman >>")
    pages_idx = add("PAGES_PLACEHOLDER")
    # page objects (each with its own content stream)
    page_ids = []
    for p, body in enumerate(paras):
        stream = f"BT /F1 11 Tf 72 720 Td\n{body}\nET"
        content = add(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        page_id = add(f"<< /Type /Page /Parent {pages_idx} 0 R /MediaBox [0 0 612 792] "
                      f"/Resources << /Font << /F1 {font_obj} 0 R >> >> /Contents {content} 0 R >>")
        page_ids.append(page_id)
    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs[pages_idx - 1] = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>"
    catalog = add(f"<< /Type /Catalog /Pages {pages_idx} 0 R >>")
    info = add(f"<< /Title ({title}) /Producer (MyCampus) >>")
    out = "%PDF-1.4\n"
    offsets = [0]
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n"
    xref_at = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n"
    out += (f"trailer\n<< /Size {len(objs) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\n"
            f"startxref\n{xref_at}\n%%EOF\n")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(out.encode("latin-1"))


def emit_materials():
    """One lorem-ipsum PDF per module (the course Materials tab opens it)."""
    mods = [r[0] for r in db.execute("SELECT module_code FROM modules ORDER BY 1").fetchall()]
    n = 0
    for mc in mods:
        _lorem_pdf(os.path.join(OUT, "materials", f"{mc}.pdf"),
                   f"{mc} - course materials pack (lecture notes, reading list, formula sheet)")
        n += 1
    # one assets.json holding BOTH keys: writing nature here and materials there
    # (or vice versa) used to let the later write overwrite the earlier one, so
    # the deployed file lost the nature key and course cards lost their photos.
    nature = sorted(f for f in os.listdir(os.path.join(ROOT, "dashboard", "public", "assets", "nature"))
                    if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
    jdump(dict(nature=nature, materials=[f"materials/{mc}.pdf" for mc in mods]), "assets.json")
    print(f"materials: {n} PDFs, assets.json merged (nature + materials)")


if __name__ == "__main__":
    import time
    t0 = time.time()
    emit_offerings()
    emit_students()
    emit_instructors()
    emit_college()
    emit_phase4_extras()
    emit_materials()
    n_files = sum(len(f) for _, _, f in os.walk(OUT))
    print(f"wrote {n_files} JSON files into {OUT} ({time.time() - t0:.1f}s)")
