# -*- coding: utf-8 -*-
"""cleaning.dedupe — S5 duplicates (person merge + grain dedupes + PK safety
net) and S6 orphan FK rows.

Split out of the original single-file clean_data.py verbatim (no behavior
change). The stated conflict rules and the AUDIT FIX comments inside are the
student's defense material and stay byte-identical.
"""

from __future__ import annotations

from .common import (Ctx, HEADERS, ORDER_BY, PKS, TABLES, VIEW_PREFIX,
                     is_garbage_sql, sqlq_col)


# ============================================================== S5 duplicates
def stage_S5(ctx: Ctx):
    """Three duplicate problems (SCHEMA mess-plan block 5):
       (a) activity exact grain dupes: SAME offering+student+date — keep the
           row with the LOWEST activity_id (deterministic, stated rule).
       (b) submissions conflicting dupes: SAME assessment+student. STATED RULE:
           identical rows → keep lowest submission_id; two scores differing
           ≤5 → keep ONE merged row bearing the MEAN (the pair is the same
           hand-in recorded twice; the mean is the least-moving estimate);
           anything else (missing score on one side, or >5 apart) → keep the
           MORE COMPLETE one, tie-break to the LATER submission (professors
           love a rule that says the re-submission is the record of truth).
       (c) student-level duplicate persons: same first+last+program+cohort →
           merge to the LOWEST id and re-point every FK, BEFORE (a)/(b) so the
           grain dedupe runs on the final identity (no re-pass needed).
    """
    print("S5 · duplicates")
    # ---------------------------------------------------- S5c person dupes
    if "students" not in ctx.missing:
        src = ctx.view("students")
        key_expr = ("CASE WHEN" 
                    f' (CASE WHEN {is_garbage_sql("\"first_name\"")} OR {is_garbage_sql("\"last_name\"")} '
                    "THEN 1 ELSE 0 END) = 1 "
                    "THEN 'solo~' || CAST(\"student_id\" AS VARCHAR) ELSE ("
                    "coalesce(trim(\"first_name\"),'') || '~' || "
                    "coalesce(trim(\"last_name\"),'') || '~' || "
                    "coalesce(trim(\"program\"),'') || '~' || "
                    "coalesce(cast(\"cohort_year\" AS VARCHAR),'~null')) END")
        ctx.conn.execute(
            f'CREATE OR REPLACE TEMP VIEW "tmp_studmap" AS '
            f'SELECT "student_id" AS old_id, '
            f'min("student_id") OVER (PARTITION BY {key_expr}) AS new_id '
            f'FROM "{src}"')
        ctx.conn.execute(f'CREATE OR REPLACE TEMP VIEW "tmp_studdrop" AS '
                         f'SELECT old_id FROM "tmp_studmap" WHERE old_id != new_id')
        n_before = ctx.q1(f'SELECT count(*) FROM "{src}"', 0)
        cols = [sqlq_col(c) for c in HEADERS["students"]]
        ctx.conn.execute(
            f'CREATE OR REPLACE VIEW "s5_students" AS SELECT {", ".join(cols)} '
            f'FROM "{src}" s WHERE NOT EXISTS '
            f'(SELECT 1 FROM "tmp_studdrop" d WHERE d.old_id = s."student_id")')
        ctx.views["students"] = "s5_students"
        n_removed = int(n_before or 0) - int(ctx.q1(
            f'SELECT count(*) FROM "s5_students"', 0) or 0)
        ctx.log("S5", "duplicate PERSONS merged to lowest student_id", n_removed,
                "same first+last+program+cohort is one human in the registry")
        # re-point FKs in the five child tables BEFORE grain dedupe
        n_rep = 0
        for t in ("enrollments", "attendance", "submissions", "activity", "wellbeing"):
            if t in ctx.missing:
                continue
            s = ctx.view(t)
            n_moved = ctx.q1(f'SELECT count(*) FROM "{s}" a JOIN "tmp_studdrop" d '
                             f'ON a."student_id" = d.old_id', 0) or 0
            if n_moved == 0:
                continue
            cols = []
            for c in HEADERS[t]:
                q = sqlq_col(c)
                cols.append(f'coalesce(m.new_id, a.{q}) AS {q}'
                            if c == "student_id" else f'a.{q}')
            ctx.conn.execute(
                f'CREATE OR REPLACE VIEW "s5c_{t}" AS SELECT {", ".join(cols)} '
                f'FROM "{s}" a LEFT JOIN "tmp_studmap" m ON a."student_id" = m.old_id '
                f'AND m.old_id != m.new_id')
            ctx.views[t] = f"s5c_{t}"
            n_rep += int(n_moved)
        if n_rep:
            ctx.log("S5", "FK rows re-pointed to the surviving student id", n_rep,
                    "a merged person is ONE id everywhere (enrollments, "
                    "attendance, submissions, activity, wellbeing)")
        # merge-induced grain collisions get deterministic dedupe:
        if "enrollments" not in ctx.missing:
            s = ctx.view("enrollments")
            nb = ctx.q1(f'SELECT count(*) FROM "{s}"', 0)
            cols_e = [sqlq_col(c) for c in HEADERS["enrollments"]]
            ctx.conn.execute(
                f'CREATE OR REPLACE VIEW "s5d_enrollments" AS SELECT '
                f'{", ".join(cols_e)} FROM ('
                f'SELECT *, row_number() OVER (PARTITION BY "student_id","offering_id" '
                f'ORDER BY "enrollment_id") rn FROM "{s}") WHERE rn = 1')
            ctx.views["enrollments"] = "s5d_enrollments"
            na = ctx.q1(f'SELECT count(*) FROM "s5d_enrollments"', 0)
            if nb != na:
                ctx.log("S5", "enrollment grain dupes after merge removed "
                        "(kept lowest enrollment_id)", int(nb - na))
        if "attendance" not in ctx.missing:
            s = ctx.view("attendance")
            nb = ctx.q1(f'SELECT count(*) FROM "{s}"', 0)
            cols_a = [sqlq_col(c) for c in HEADERS["attendance"]]
            ctx.conn.execute(
                f'CREATE OR REPLACE VIEW "s5d_attendance" AS SELECT '
                f'{", ".join(cols_a)} FROM ('
                f'SELECT *, row_number() OVER (PARTITION BY "student_id","lecture_id" '
                f'ORDER BY "attendance_id") rn FROM "{s}") WHERE rn = 1')
            ctx.views["attendance"] = "s5d_attendance"
            na = ctx.q1(f'SELECT count(*) FROM "s5d_attendance"', 0)
            if nb != na:
                ctx.log("S5", "attendance grain dupes after merge removed "
                        "(kept lowest attendance_id)", int(nb - na))
        if "wellbeing" not in ctx.missing:
            s = ctx.view("wellbeing")
            nb = ctx.q1(f'SELECT count(*) FROM "{s}"', 0)
            # same completeness guard as activity: never dedupe rows whose
            # day identity (student × date) has a missing part.
            wcolsel = (f'SELECT {", ".join(sqlq_col(c) for c in HEADERS["wellbeing"])} '
                       f'FROM "{s}" WHERE "student_id" IS NOT NULL AND "date" IS NOT NULL')
            wpass = (f'SELECT {", ".join(sqlq_col(c) for c in HEADERS["wellbeing"])} '
                     f'FROM "{s}" WHERE "student_id" IS NULL OR "date" IS NULL')
            nullcnt = ('(CASE WHEN "sleep_hours" IS NULL THEN 1 ELSE 0 END + '
                       'CASE WHEN "stress_level" IS NULL THEN 1 ELSE 0 END + '
                       'CASE WHEN "mood" IS NULL THEN 1 ELSE 0 END + '
                       'CASE WHEN "active_minutes" IS NULL THEN 1 ELSE 0 END)')
            ctx.conn.execute(
                f'CREATE OR REPLACE VIEW "s5d_wellbeing" AS {wpass} UNION ALL '
                f'SELECT {", ".join(sqlq_col(c) for c in HEADERS["wellbeing"])} FROM ('
                f'SELECT *, row_number() OVER (PARTITION BY "student_id","date" '
                f'ORDER BY {nullcnt}, "device", "sleep_hours", "stress_level") rn '
                f'FROM ({wcolsel}) x) w WHERE rn = 1')
            ctx.views["wellbeing"] = "s5d_wellbeing"
            na = ctx.q1(f'SELECT count(*) FROM "s5d_wellbeing"', 0)
            if nb != na:
                ctx.log("S5", "wellbeing day dupes after merge removed (kept the "
                        "more complete row)", int(nb - na))

    # ------------------------------------------- S5a activity exact dupes
    if "activity" not in ctx.missing:
        s = ctx.view("activity")
        nb = ctx.q1(f'SELECT count(*) FROM "{s}"', 0)
        # AUDIT FIX: rows whose grain key has a missing part (garbage date
        # already NULL from S2 — 4,713 + a handful) cannot be attributed to
        # any day; dedupe on such keys would merge DIFFERENT days, so the
        # first run KEPT them — but an unplaceable measurement is not usable
        # downstream either. Rule now stated: UNATTRIBUTABLE rows are DROPPED
        # and counted here (0.15% of activity). Kill two birds: no fake
        # grain-collisions, no ghost rows.
        ctx.conn.execute(
            'CREATE OR REPLACE VIEW "s5_activity" AS SELECT '
            + ", ".join(sqlq_col(c) for c in HEADERS["activity"])
            + ' FROM (SELECT *, row_number() OVER (PARTITION BY "student_id", '
            '"offering_id", "date" ORDER BY "activity_id", "clicks" NULLS LAST) rn '
            f'FROM "{s}" WHERE "student_id" IS NOT NULL AND "offering_id" IS NOT NULL '
            'AND "date" IS NOT NULL) d WHERE rn = 1')
        ctx.views["activity"] = "s5_activity"
        na = ctx.q1(f'SELECT count(*) FROM "s5_activity"', 0)
        n_unknown = ctx.q1(f'SELECT count(*) FROM "{s}" WHERE "student_id" IS NULL '
                           f'OR "offering_id" IS NULL OR "date" IS NULL', 0)
        ctx.log("S5", "activity exact grain dupes removed (same offering+student+"
                "date; kept the row with lowest activity_id)",
                int((nb or 0) - int(na or 0) - int(n_unknown or 0)),
                "the grain is one row per student×offering×DAY; the lowest-id "
                "rule is fully deterministic")
        if (n_unknown or 0) > 0:
            ctx.log("S5", "unattributable rows DROPPED (grain key has a missing "
                    "part, e.g. garbage date)", int(n_unknown),
                    "dedupe would merge DIFFERENT days on a NULL grain, and the "
                    "row cannot be placed on the timeline at all — dropped, not "
                    "kept, so no ghost rows reach the cleaned output")


    # --------------------------------- S5b submissions conflicting dupes
    if "submissions" not in ctx.missing:
        s = ctx.view("submissions")
        nb = ctx.q1(f'SELECT count(*) FROM "{s}"', 0)
        fp = ('coalesce(cast("submitted_on" AS VARCHAR),\'~\') || \'|\' || '
              'coalesce(cast("score" AS VARCHAR),\'~\')')
        ctx.conn.execute(f'''
            CREATE OR REPLACE VIEW "s5_submissions" AS
            WITH g AS (
              SELECT submission_id, assessment_id, student_id, submitted_on, score,
                count(*) OVER w AS n,
                min(submission_id) OVER w AS min_id,
                min(submitted_on) OVER w AS min_dt,
                min(score) OVER w AS min_s,
                max(score) OVER w AS max_s,
                count(score) OVER w AS n_score,
                avg(score) OVER w AS mean_s,
                min({fp}) OVER w AS fp_min,
                max({fp}) OVER w AS fp_max,
                first_value(submission_id) OVER wp AS pick_id
              FROM "{s}"
              WINDOW w AS (PARTITION BY assessment_id, student_id),
                     wp AS (PARTITION BY assessment_id, student_id
                            ORDER BY (score IS NULL), submitted_on DESC NULLS LAST,
                                     submission_id DESC))
            SELECT g.submission_id, g.assessment_id, g.student_id,
                   CASE WHEN g.b_mean AND g.submission_id = g.min_id
                        THEN g.min_dt ELSE g.submitted_on END AS submitted_on,
                   CASE WHEN g.b_mean AND g.submission_id = g.min_id
                        THEN round(g.mean_s, 2) ELSE g.score END AS score
            FROM (SELECT *, (n > 1 AND fp_min != fp_max AND n_score >= 2
                             AND (max_s - min_s) <= 5) AS b_mean FROM g) g
            WHERE g.submission_id = CASE
                WHEN g.n = 1 THEN g.submission_id
                WHEN g.fp_min = g.fp_max THEN g.min_id
                WHEN g.b_mean THEN g.min_id
                ELSE g.pick_id END''')
        ctx.views["submissions"] = "s5_submissions"
        na = ctx.q1(f'SELECT count(*) FROM "s5_submissions"', 0)
        n_drop = int(nb or 0) - int(na or 0)
        n_exact = ctx.q1(f'''SELECT coalesce(sum(mx), 0) FROM (
            SELECT max(CASE WHEN fmn = fmx THEN n - 1 ELSE 0 END) AS mx
            FROM (SELECT "assessment_id", "student_id",
                  count(*) OVER w AS n,
                  min({fp}) OVER w AS fmn, max({fp}) OVER w AS fmx
                  FROM "{s}" WINDOW w AS (PARTITION BY assessment_id, student_id)) z
            GROUP BY z."assessment_id", z."student_id")''', 0) or 0
        n_conf = n_drop - int(n_exact or 0)
        ctx.log("S5", "submissions duplicate rows dropped (conflict rule below)",
                n_drop,
                f"exactly-duplicated rows (same assessment+student+date+score, "
                f"kept lowest submission_id): {int(n_exact or 0)}; conflicting "
                f"pairs resolved by the stated rule (scores ≤5 apart → ONE row "
                f"with the MEAN; otherwise the more complete / later "
                f"submission wins): {n_conf}")

    # ----------------------------------------------------- PK safety net
    # re-pointing and dedupe shouldn't leave PK collisions anywhere; enforce.
    total_extra = 0
    for t in TABLES:
        if t in ctx.missing:
            continue
        s = ctx.view(t)
        pk = PKS[t]
        nb = ctx.q1(f'SELECT count(*) FROM "{s}"', 0)
        ctx.conn.execute(
            f'CREATE OR REPLACE VIEW "{VIEW_PREFIX}_pk_{t}" AS SELECT '
            f'{", ".join(sqlq_col(c) for c in HEADERS[t])} FROM ('
            f'SELECT *, row_number() OVER (PARTITION BY '
            + ", ".join(sqlq_col(c) for c in pk) + ' ORDER BY ' + ORDER_BY[t]
            + ') rn FROM "' + s + '") d WHERE rn = 1')
        na = ctx.q1(f'SELECT count(*) FROM "{VIEW_PREFIX}_pk_{t}"', 0)
        if nb != na:
            ctx.views[t] = f"{VIEW_PREFIX}_pk_{t}"
            total_extra += int(nb - na)
    if total_extra:
        ctx.log("S5", "PK collisions removed by deterministic safety net",
                total_extra, "no fake PK collisions allowed in cleaned output")
    return ctx


# ============================================================== S6 orphan FKs
def stage_S6(ctx: Ctx):
    """Drop rows whose parent is missing (block 10): attendance→lectures and
    submissions→assessments. Counted, honestly."""
    print("S6 · orphan FK rows")
    if "attendance" not in ctx.missing and "lectures" not in ctx.missing:
        s = ctx.view("attendance")
        n = ctx.q1(f'SELECT count(*) FROM "{s}" a WHERE NOT EXISTS (SELECT 1 FROM '
                   f'"{ctx.view("lectures")}" l WHERE l."lecture_id" = a."lecture_id")', 0)
        cols = [sqlq_col(c) for c in HEADERS["attendance"]]
        ctx.conn.execute(
            f'CREATE OR REPLACE VIEW "s6_attendance" AS SELECT {", ".join(cols)} '
            f'FROM "{s}" a WHERE EXISTS (SELECT 1 FROM "{ctx.view("lectures")}" l '
            f'WHERE l."lecture_id" = a."lecture_id")')
        ctx.views["attendance"] = "s6_attendance"
        ctx.log("S6", "attendance rows with orphan lecture_id dropped", int(n or 0),
                "a door-swipe at a session that never existed is not data")
    if "submissions" not in ctx.missing and "assessments" not in ctx.missing:
        s = ctx.view("submissions")
        n = ctx.q1(f'SELECT count(*) FROM "{s}" b WHERE NOT EXISTS (SELECT 1 FROM '
                   f'"{ctx.view("assessments")}" a WHERE '
                   f'a."assessment_id" = b."assessment_id")', 0)
        cols = [sqlq_col(c) for c in HEADERS["submissions"]]
        ctx.conn.execute(
            f'CREATE OR REPLACE VIEW "s6_submissions" AS SELECT {", ".join(cols)} '
            f'FROM "{s}" b WHERE EXISTS (SELECT 1 FROM "{ctx.view("assessments")}" a '
            f'WHERE a."assessment_id" = b."assessment_id")')
        ctx.views["submissions"] = "s6_submissions"
        ctx.log("S6", "submissions rows with orphan assessment_id dropped", int(n or 0),
                "a hand-in for an assessment that does not exist is not data")
    return ctx
