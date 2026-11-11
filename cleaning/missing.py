# -*- coding: utf-8 -*-
"""cleaning.missing — S9 imputations + the MNAR refusal.

Split out of the original single-file clean_data.py verbatim (no behavior
change). The MNAR refusal, the MAR mode-within-region and the MCAR temporal
median comments are defense material and stay untouched.
"""

from __future__ import annotations

from .common import Ctx, HEADERS, sqlq_col


# ================================================================ S9 missing
def stage_S9(ctx: Ctx):
    """Missing-data theory in practice (SCHEMA block 8):
    · submissions.score is MNAR — the missing-ness DEPENDS ON the (low) value
      itself, so any imputation would invent the very thing we search for.
      Decision: NEVER impute. The honest alternatives are (i) report that low
      scores are under-represented and (ii) show the sensitivity in the
      report (mean change if the missing tail existed).
    · students.imd_band is MAR (missing by commute pattern per SCHEMA) so we
      impute with the MODE within the same region; cells whose region is
      unknown stay NULL and are reported as the no-impute count (honesty).
    · wellbeing sleep/stress/mood blanks are mostly MCAR → per student-day the
      TEMPORAL MEDIAN of the same student within ±5 days (of-week agnostic),
      falling back to the student's all-days median, then NULL honestly.
    · active_minutes on device B only (device-A gaps are a DIFFERENT
      problem — leave them visible rather than paper over them): student
      median.
    · activity clicks garbage cells (~MCAR) → student-week median
      (interpreted literally: median of that student's clicks in the
      calendar week, across offerings), fallback student median.
    """
    print("S9 · missing data (imputations + the MNAR refusal)")
    ctx.stats_mnar = {}
    if "submissions" not in ctx.missing:
        s = ctx.view("submissions")
        n_null = ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "score" IS NULL', 0) or 0
        mo = ctx.q1(f'SELECT avg("score") FROM "{s}" WHERE "score" IS NOT NULL', None)
        ctx.stats_mnar = {"n_null_scores_kept": int(n_null),
                          "mean_observed_scores": round(mo, 4) if mo is not None else None}
        ctx.log("S9", "MNAR: submissions.score NULLs left NULL (imputed NOTHING)",
                int(n_null),
                "low scores under-represented; the selection effect and its "
                "sensitivity are quantified in the report, not hidden behind "
                "synthetic numbers")

    # ---- students.imd_band (MAR) : mode within region
    if "students" not in ctx.missing:
        s = ctx.view("students")
        ctx.conn.execute(f'''
            CREATE OR REPLACE TEMP VIEW "tmp_imdmode" AS
            WITH m AS (SELECT "region", "imd_band", count(*) AS c
                       FROM "{s}" WHERE "imd_band" IS NOT NULL AND "region" IS NOT NULL
                       GROUP BY 1, 2),
                 r AS (SELECT "region", "imd_band",
                              row_number() OVER (PARTITION BY "region"
                                                 ORDER BY c DESC, "imd_band") AS rn
                       FROM m)
            SELECT "region", "imd_band" FROM r WHERE rn = 1''')
        nb_band = ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "imd_band" IS NULL', 0) or 0
        cols = []
        for c in HEADERS["students"]:
            q = sqlq_col(c)
            if c == "imd_band":
                cols.append(f'CASE WHEN s.{q} IS NULL THEN m."imd_band" '
                            f'ELSE s.{q} END AS {q}')
            else:
                cols.append(f's.{q}')
        ctx.conn.execute(
            f'CREATE OR REPLACE VIEW "s9_students" AS SELECT {", ".join(cols)} '
            f'FROM "{s}" s LEFT JOIN "tmp_imdmode" m USING ("region")')
        ctx.views["students"] = "s9_students"
        nb_after = ctx.q1('SELECT count(*) FROM "s9_students" WHERE "imd_band" IS NULL', 0) or 0
        n_imp = int(nb_band - nb_after)
        n_noimp = int(nb_after)
        ctx.log("S9", "imd_band imputed with mode within the same region", n_imp,
                "MAR (missingness follows commute/device); the honest fallback: "
                + f"{n_noimp} rows kept NULL because their region had no "
                "imputable mode (reported, not hidden)")
        ctx.stats_imd = {"imputed": n_imp, "kept_null": n_noimp}

    # ---- wellbeing: temporal median ±5 days, fallback student median
    if "wellbeing" not in ctx.missing:
        s = ctx.view("wellbeing")
        before = {f: ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "{f}" IS NULL', 0) or 0
                  for f in ("sleep_hours", "stress_level", "mood", "active_minutes")}
        wi = 'INTERVAL 5 DAY'
        ctx.conn.execute(f'''
            CREATE OR REPLACE VIEW "s9_wellbeing" AS
            WITH w AS (
              SELECT *,
                median("sleep_hours") OVER (PARTITION BY "student_id" ORDER BY "date"
                    RANGE BETWEEN {wi} PRECEDING AND {wi} FOLLOWING) AS _s5,
                median("stress_level") OVER (PARTITION BY "student_id" ORDER BY "date"
                    RANGE BETWEEN {wi} PRECEDING AND {wi} FOLLOWING) AS _t5,
                median("mood") OVER (PARTITION BY "student_id" ORDER BY "date"
                    RANGE BETWEEN {wi} PRECEDING AND {wi} FOLLOWING) AS _m5,
                median("sleep_hours") OVER (PARTITION BY "student_id") AS _sall,
                median("stress_level") OVER (PARTITION BY "student_id") AS _tall,
                median("mood") OVER (PARTITION BY "student_id") AS _mall,
                median("active_minutes") OVER (PARTITION BY "student_id") AS _aall
              FROM "{s}")
            SELECT "student_id", "date",
              CASE WHEN "sleep_hours" IS NOT NULL THEN "sleep_hours"
                   WHEN _s5 IS NOT NULL THEN round(_s5, 2)
                   WHEN _sall IS NOT NULL THEN round(_sall, 2) END AS "sleep_hours",
              CASE WHEN "stress_level" IS NOT NULL THEN "stress_level"
                   ELSE cast(round(coalesce(_t5, _tall), 0) AS BIGINT) END AS "stress_level",
              CASE WHEN "mood" IS NOT NULL THEN "mood"
                   ELSE cast(round(coalesce(_m5, _mall), 0) AS BIGINT) END AS "mood",
              CASE WHEN "active_minutes" IS NOT NULL THEN "active_minutes"
                   WHEN "device" = 'B' AND _aall IS NOT NULL
                        THEN cast(round(_aall, 0) AS BIGINT) END AS "active_minutes",
              "device"
            FROM w''')
        ctx.views["wellbeing"] = "s9_wellbeing"
        after = {f: ctx.q1(f'SELECT count(*) FROM "s9_wellbeing" WHERE "{f}" IS NULL', 0) or 0
                 for f in ("sleep_hours", "stress_level", "mood", "active_minutes")}
        ctx.stats_wellbeing = {f: int(before[f] - after[f]) for f in before}
        ctx.log("S9", "wellbeing sleep_hours imputed (temporal median ±5d of same "
                "student; fallback student median)", ctx.stats_wellbeing["sleep_hours"],
                "mostly MCAR; the window is of-week-agnostic on purpose")
        ctx.log("S9", "wellbeing stress_level imputed (same temporal median idea)",
                ctx.stats_wellbeing["stress_level"])
        ctx.log("S9", "wellbeing mood imputed (same temporal median idea)",
                ctx.stats_wellbeing["mood"])
        ctx.log("S9", "wellbeing active_minutes imputed for DEVICE-B gaps only "
                "(student median)", ctx.stats_wellbeing["active_minutes"],
                "device-A gaps are a different story (kept visible, not imputed)")

    # ---- activity clicks: student-week median, fallback student median
    if "activity" not in ctx.missing:
        s = ctx.view("activity")
        nb = ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "clicks" IS NULL', 0) or 0
        ctx.conn.execute(f'''
            CREATE OR REPLACE VIEW "s9_activity" AS
            WITH w AS (
              SELECT *,
                median("clicks") OVER (PARTITION BY "student_id",
                                       date_trunc('week', "date")) AS _mw,
                median("clicks") OVER (PARTITION BY "student_id") AS _ma
              FROM "{s}")
            SELECT "activity_id", "offering_id", "student_id", "date",
              CASE WHEN "clicks" IS NOT NULL THEN "clicks"
                   WHEN _mw IS NOT NULL THEN cast(round(_mw, 0) AS BIGINT)
                   WHEN _ma IS NOT NULL THEN cast(round(_ma, 0) AS BIGINT)
              END AS "clicks"
            FROM w''')
        ctx.views["activity"] = "s9_activity"
        na = ctx.q1('SELECT count(*) FROM "s9_activity" WHERE "clicks" IS NULL', 0) or 0
        ctx.stats_clicks = {"imputed": int(nb - na), "kept_null": int(na)}
        ctx.log("S9", "activity clicks garbage cells imputed (student-week median; "
                "fallback student median)", ctx.stats_clicks["imputed"],
                "neutral central value; no fancy model is justified for one "
                "corrupted counter cell")
    return ctx
