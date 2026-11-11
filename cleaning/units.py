# -*- coding: utf-8 -*-
"""cleaning.units — S7 unit chaos (sleep in minutes) and S8 device-A offset
estimation + subtraction.

Split out of the original single-file clean_data.py verbatim (no behavior
change). S8's estimation story (matched-day comparison, no ground truth) is
defense material and stays untouched.
"""

from __future__ import annotations

from .common import Ctx, HEADERS, sqlq_col


# ================================================================ S7 unit fix
def stage_S7(ctx: Ctx):
    """sleep_hours > 24 means the diary recorded MINUTES: divide by 60 and
    round 2. After the unit repair, sleep still >16h is implausible → NULL
    (the same '999-grade' logic: an impossible magnitude is a defect)."""
    print("S7 · unit chaos (sleep in minutes)")
    if "wellbeing" in ctx.missing:
        return ctx
    s = ctx.view("wellbeing")
    n_min = ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "sleep_hours" > 24', 0) or 0
    n_neg = ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "sleep_hours" < 0', 0) or 0
    cols7 = []
    for c in HEADERS["wellbeing"]:
        q = sqlq_col(c)
        cols7.append(f'CASE WHEN {q} > 24 THEN round({q} / 60.0, 2) '
                     f'WHEN {q} < 0 THEN NULL ELSE {q} END AS {q}'
                     if c == "sleep_hours" else q)
    ctx.conn.execute(
        'CREATE OR REPLACE VIEW "s7a_wellbeing" AS SELECT ' + ", ".join(cols7) +
        f' FROM "{s}"')
    n_impl = ctx.q1('SELECT count(*) FROM "s7a_wellbeing" WHERE "sleep_hours" > 16', 0)
    cols = []
    for c in HEADERS["wellbeing"]:
        q = sqlq_col(c)
        cols.append(f'CASE WHEN {q} > 16 THEN NULL ELSE {q} END AS {q}'
                    if c == "sleep_hours" else q)
    ctx.conn.execute(
        'CREATE OR REPLACE VIEW "s7_wellbeing" AS SELECT ' + ", ".join(cols) +
        ' FROM "s7a_wellbeing"')
    ctx.views["wellbeing"] = "s7_wellbeing"
    ctx.log("S7", "sleep recorded in MINUTES converted (÷60, rounded 2)",
            int(n_min), "sleep >24h is impossible in hours and matches a "
            "minutes-scale entry")
    if n_neg:
        ctx.log("S7", "negative sleep_hours nulled", int(n_neg), "impossible")
    ctx.log("S7", "still-plausible? sleep >16h nulled even after unit fix",
            int(n_impl), "a 999-grade datum at sleep level: 16h+ is a defect, "
            "not a nap")
    return ctx


# ========================================================= S8 systematic error
def stage_S8(ctx: Ctx):
    """THE Showcase: device-A sleep offset, estimated WITHOUT ground truth.
    Estimator: compare device A vs device B sleep distributions over the SAME
    calendar days — matched day set (a shared date ⇒ same weekday & same
    opt-in cohort), restricted to rows that survived S2/S4/S7 cleanups so the
    estimate is not poisoned by defects. offset_A = mean(A days) - mean(B days).
    If |offset| < 0.2h → treat as random bias noise, take NO action.
    Otherwise subtract it from every device-A row."""
    print("S8 · device-A systematic sleep offset")
    if "wellbeing" in ctx.missing:
        return ctx
    s = ctx.view("wellbeing")
    days = ctx.conn.execute(f'''
        SELECT count(*) FROM (
          SELECT DISTINCT "date" FROM "{s}" WHERE "device" = 'A' AND "sleep_hours" IS NOT NULL
          INTERSECT
          SELECT DISTINCT "date" FROM "{s}" WHERE "device" = 'B' AND "sleep_hours" IS NOT NULL
        )''').fetchone()[0]
    res = ctx.conn.execute(f'''
        WITH matched AS (
          SELECT "date" FROM "{s}" WHERE "device" = 'A' AND "sleep_hours" IS NOT NULL
          INTERSECT
          SELECT "date" FROM "{s}" WHERE "device" = 'B' AND "sleep_hours" IS NOT NULL)
        SELECT
          (SELECT avg("sleep_hours") FROM "{s}" w JOIN matched m ON w."date" = m."date"
            WHERE "device" = 'A'),
          (SELECT avg("sleep_hours") FROM "{s}" w JOIN matched m ON w."date" = m."date"
            WHERE "device" = 'B')''').fetchone()
    avgA, avgB = res
    est = None
    if avgA is not None and avgB is not None:
        est = round(avgA - avgB, 4)
    ctx.offset_est = est
    n_matched_days = int(days or 0)
    ctx.log("S8", "matched day set size (dates reporting BOTH devices)", n_matched_days,
            "same calendar day ⇒ same weekday and same opt-in cohort")
    ctx.log("S8", "estimated device-A sleep offset (hours)",
            est if est is not None else 0,
            "mean(A on matched days) − mean(B on matched days); no ground truth needed")
    if est is None:
        ctx.log("S8", "no matched A/B days — offset NOT applied", 0)
        return ctx
    if abs(est) < 0.2:
        ctx.log("S8", "|offset| < 0.2h → treated as bias noise, NO action taken", 1,
                "a sub-0.2h average could be ordinary device noise")
        return ctx
    cols = []
    for c in HEADERS["wellbeing"]:
        q = sqlq_col(c)
        if c == "sleep_hours":
            cols.append(f'CASE WHEN "device" = \'A\' AND {q} IS NOT NULL AND {q} - '
                        f'{est!r} < 0 THEN NULL WHEN "device" = \'A\' AND {q} IS NOT NULL '
                        f'THEN round({q} - {est!r}, 2) ELSE {q} END AS {q}')
        else:
            cols.append(q)
    ctx.conn.execute('CREATE OR REPLACE VIEW "s8_wellbeing" AS SELECT '
                     + ", ".join(cols) + f' FROM "{s}"')
    ctx.views["wellbeing"] = "s8_wellbeing"
    n_a = ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "device" = \'A\' AND '
                 f'"sleep_hours" IS NOT NULL', 0) or 0
    ctx.offset_applied = True
    ctx.log("S8", "offset SUBTRACTED from device-A sleep rows", int(n_a),
            f"estimated {est} applied; every device-A row now compares "
            "fairly against device-B rows")
    return ctx
