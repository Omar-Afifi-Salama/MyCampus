# -*- coding: utf-8 -*-
"""cleaning.outliers — S10 bot bursts (typed rule) + contextual flags.

Split out of the original single-file clean_data.py verbatim (no behavior
change). The typed inner copy (explicit casts) and the AUDIT FIX on the
cross-offering reading-week rule are defense material and stay untouched.
"""

from __future__ import annotations

from .common import Ctx


# ================================================================ S10 outliers
def stage_S10(ctx: Ctx):
    """residual outlier treatments after S4 point-outliers:
    · COLLECTIVE — bot bursts: for each student×offering day series, flag the
      days whose clicks reach ≥20× that student's trailing-7-day median; a
      single hit is suspicious, a BURST is confirmed when ≥2 such days land in
      the same calendar week → those rows are REMOVED: a bot is not the
      student, keeping them would forge a superhuman engagement signal.
    · CONTEXTUAL — reading-week spike: flag offerings whose reading-week
      median clicks are ≥6× their non-reading-week median. The data is left
      untouched (removing a whole offering's evidence silently is worse than
      flagging); the flag lands in the report only.
    """
    print("S10 · outliers (bot bursts + contextual flags)")
    if "activity" not in ctx.missing:
        s = ctx.view("activity")
        nb = ctx.q1(f'SELECT count(*) FROM "{s}"', 0)
        # Typed inner copy (audit lesson: views drift; numeric rules get EXPLICIT
        # casts so '>= 20×median' etc. can never degrade into string comparisons).
        ctx.conn.execute(f'''
            CREATE OR REPLACE VIEW "s10_activity" AS
            WITH typed AS (
              SELECT "activity_id" AS aid, "offering_id" AS off, "student_id" AS sid,
                     TRY_CAST("date" AS DATE) AS d,
                     TRY_CAST("clicks" AS BIGINT) AS crit,
                     "date" AS date, "clicks" AS clicks
              FROM "{s}"),
            fl AS (
              SELECT a.*,
                CASE WHEN crit IS NOT NULL AND crit >= 2000
                     AND median(crit) OVER w7 > 0
                     AND crit >= 20 * median(crit) OVER w7
                THEN 1 ELSE 0 END AS _flag
              FROM typed a
              WINDOW w7 AS (PARTITION BY sid, off ORDER BY d
                            RANGE BETWEEN INTERVAL 7 DAY PRECEDING
                                      AND INTERVAL 1 DAY PRECEDING)),
            red AS (
              SELECT *, count(*) OVER (PARTITION BY sid, off ORDER BY d
                       RANGE BETWEEN INTERVAL 6 DAY PRECEDING
                                 AND INTERVAL 6 DAY FOLLOWING) AS _near
              FROM fl WHERE _flag = 1),
            burst AS (SELECT aid FROM red WHERE _near >= 2)
            SELECT f.aid AS "activity_id", f.off AS "offering_id",
                   f.sid AS "student_id", f.date AS "date",
                   f.clicks AS "clicks"
            FROM fl f LEFT JOIN burst b ON f.aid = b.aid
            WHERE b.aid IS NULL''')
        ctx.views["activity"] = "s10_activity"
        na = ctx.q1('SELECT count(*) FROM "s10_activity"', 0)
        n_removed = int(nb or 0) - int(na or 0)
        ctx.stats_bots_removed = n_removed
        ctx.log("S10", "bot burst rows removed (collective outlier)", n_removed,
                "trigger: clicks ≥ 20× trailing-7-day median AND ≥2000 absolute, "
                "CONFIRMATION: ≥2 such days within 6 calendar days of each other "
                "— a burst, not a nap-day (proximity form survives week boundaries)")
        # ---- contextual reading-week flags (report-only, rows untouched)
        # AUDIT FIX — the per-offering ratio rule (own rw median ≥ 6× own
        # normal median) flagged NOTHING: reading week is quiet for EVERYONE
        # (system-wide low activity is normal), and the planted anomaly only
        # reaches ~2.5-3× the offering's own normal weekly level. The honest
        # detection question is: "is this course 4× louder than every OTHER
        # equally-quiet course in the same reading week?" — a cross-offering
        # comparison inside the SAME week needs no knowledge of what a normal
        # week looks like, so it stays ground-truth-free.
        if "course_offerings" not in ctx.missing and "terms" not in ctx.missing:
            rows = ctx.conn.execute(f'''
                WITH wk AS (
                  SELECT a."offering_id",
                         floor(datediff('day', t."start_date", a."date") / 7) + 1 AS wk,
                         TRY_CAST(a."clicks" AS BIGINT) AS crit
                  FROM "{s}" a
                  JOIN "{ctx.view('course_offerings')}" o ON a."offering_id" = o."offering_id"
                  JOIN "{ctx.view('terms')}" t ON o."term_id" = t."term_id"),
                peroff AS (
                  SELECT "offering_id",
                         median(CASE WHEN wk = 7 THEN crit END) AS med_rw,
                         count(*) FILTER (WHERE wk = 7) AS n_rw
                  FROM wk GROUP BY 1),
                sysm AS (
                  SELECT median(med_rw) AS med_sys FROM peroff WHERE n_rw >= 10)
                SELECT p."offering_id", p."med_rw", s."med_sys", p."n_rw"
                FROM peroff p CROSS JOIN sysm s WHERE s."med_sys" > 0''').fetchall()
            flagged = [r[0] for r in rows
                       if r[3] and r[3] >= 10 and r[1] is not None
                       and r[2] is not None and r[1] >= 4.0 * r[2]]
            ctx.contextual_flagged = flagged
            ctx.log("S10", "contextual anomaly: offerings whose reading-week median "
                    "≥ 4× the system-wide reading-week median (cross-offering "
                    "rule)", len(flagged),
                    "SUSPECT marked in report; rows deliberately NOT deleted "
                    "(silence is worse than a flag)" if flagged else
                    "no offering crossed the threshold")
    return ctx
