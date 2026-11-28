"""eda.db — the duckdb layer: CSV registration + shared temp tables."""

import os

import duckdb


EXPECTED = ("students", "enrollments", "course_offerings", "terms", "lectures",
            "attendance", "assessments", "submissions", "activity",
            "wellbeing", "modules")


def build_db(indir):
    """Open duckdb, register the CSVs, build the shared temp tables."""
    def _csv(t):
        p = os.path.join(indir, t + ".csv")
        if not os.path.exists(p):
            p += ".gz"          # the committed dataset is gzipped
        return p
    missing = [t for t in EXPECTED if not os.path.exists(_csv(t))]
    if missing:
        raise SystemExit("missing tables in %s: %s" % (indir, ", ".join(missing)))
    db = duckdb.connect()
    v = lambda t: "read_csv_auto(%r, header=true)" % (_csv(t),)

    # FROZEN-header spot check — warn only (cleaned dir may be mid-regeneration)
    hdr_notes = []
    frozen = {
        "enrollments": "enrollment_id,student_id,offering_id,registered_on,"
                       "unregistered_on,final_result",
        "submissions": "submission_id,assessment_id,student_id,submitted_on,score",
        "students": "student_id,first_name,last_name,gender,cohort_year,program,"
                    "imd_band,region,campus_resident,commute_minutes,prior_gpa",
    }
    for tbl, want in frozen.items():
        got = [c[0] for c in db.execute("SELECT * FROM %s LIMIT 0" % v(tbl)).description]
        if got != want.split(","):
            hdr_notes.append("%s header drifted: %s" % (tbl, ",".join(got)))

    db.execute("""
        CREATE TEMP TABLE en_base AS
        SELECT e.enrollment_id, e.student_id, o.offering_id, o.module_code,
               o.term_id, t.is_current, t.start_date,
               try_cast(t.is_current AS BOOLEAN) AS is_current_flag,
               s.imd_band, try_cast(s.prior_gpa AS DOUBLE) AS prior_gpa,
               s.gender, s.program, s.cohort_year,
               e.final_result
        FROM {enr} e
        JOIN {off} o USING(offering_id)
        JOIN {trm} t ON o.term_id = t.term_id
        JOIN {stu} s ON s.student_id = e.student_id
    """.format(enr=v("enrollments"), off=v("course_offerings"),
               trm=v("terms"), stu=v("students")))

    db.execute("""
        CREATE TEMP TABLE items AS
        SELECT b.enrollment_id, try_cast(a.week_due AS INT) AS week_due,
               try_cast(x.score AS DOUBLE) AS score,
               try_cast(a.weight_pct AS DOUBLE) AS weight,
               a.assessment_type
        FROM {sub} x
        JOIN {asx} a USING(assessment_id)
        JOIN en_base b
          ON b.offering_id = a.offering_id AND b.student_id = x.student_id
    """.format(sub=v("submissions"), asx=v("assessments")))
    # orphan FKs (submissions with no matching enrollment) drop out naturally.

    db.execute("""
        CREATE TEMP TABLE en_marks AS
        SELECT enrollment_id,
               SUM(score * weight / 100.0) AS wmark,
               COUNT(score)                AS n_scored,
               AVG(score)                  AS mean_score
        FROM items GROUP BY enrollment_id
    """)

    db.execute("""
        CREATE TEMP TABLE held_offer AS
        SELECT offering_id, SUM(n_held) AS held_total,
               SUM(CASE WHEN week <= 8 THEN n_held ELSE 0 END) AS held_to_wk8
        FROM (SELECT offering_id, week, COUNT(*) AS n_held
              FROM {lec} GROUP BY offering_id, week) q
        GROUP BY offering_id
    """.format(lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE held_offer_week AS
        SELECT offering_id, week, COUNT(*) AS n_held
        FROM {lec} GROUP BY offering_id, week
    """.format(lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE en_att AS
        SELECT b.enrollment_id,
               SUM(CASE WHEN a.status IN ('present','late') THEN 1 ELSE 0 END) AS attended,
               COUNT(*) AS n_att_rows
        FROM {att} a
        JOIN {lec} l USING(lecture_id)
        JOIN en_base b ON b.offering_id = l.offering_id AND b.student_id = a.student_id
        GROUP BY b.enrollment_id
    """.format(att=v("attendance"), lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE en_clicks AS
        SELECT b.enrollment_id,
               SUM(try_cast(a.clicks AS BIGINT)) AS clicks_sum,
               COUNT(*) AS days
        FROM {act} a
        JOIN en_base b ON b.offering_id = a.offering_id AND b.student_id = a.student_id
        GROUP BY b.enrollment_id
    """.format(act=v("activity")))

    db.execute("""
        CREATE TEMP TABLE clicks_week AS
        SELECT b.enrollment_id,
               CAST(least(12, greatest(1,
                    FLOOR(DATEDIFF('day', b.start_date, a.date) / 7) + 1)) AS INT) AS w,
               SUM(try_cast(a.clicks AS BIGINT)) AS clicks
        FROM {act} a
        JOIN en_base b ON b.offering_id = a.offering_id AND b.student_id = a.student_id
        GROUP BY 1, 2
    """.format(act=v("activity")))

    db.execute("""
        CREATE TEMP TABLE att_week AS
        SELECT b.enrollment_id, l.week AS w,
               SUM(CASE WHEN a.status IN ('present','late') THEN 1 ELSE 0 END) AS attended
        FROM {att} a
        JOIN {lec} l USING(lecture_id)
        JOIN en_base b ON b.offering_id = l.offering_id AND b.student_id = a.student_id
        GROUP BY 1, 2
    """.format(att=v("attendance"), lec=v("lectures")))

    db.execute("""
        CREATE TEMP TABLE wb_week AS
        SELECT b.student_id, t.term_id,
               CAST(least(12, greatest(1,
                    FLOOR(DATEDIFF('day', t.start_date, b.date) / 7) + 1)) AS INT) AS w,
               try_cast(b.sleep_hours AS DOUBLE) AS sleep_hours,
               try_cast(b.stress_level AS DOUBLE) AS stress_level,
               try_cast(b.mood AS DOUBLE) AS mood,
               b.device
        FROM {wb} b
        JOIN {trm} t ON b.date BETWEEN t.start_date AND t.end_date
    """.format(wb=v("wellbeing"), trm=v("terms")))

    db.execute("""
        CREATE TEMP TABLE deadline_weeks AS
        SELECT DISTINCT b.student_id, b.term_id, a.week_due AS w
        FROM en_base b
        JOIN {asx} a ON b.offering_id = a.offering_id
        WHERE a.assessment_type IN ('midterm', 'final_exam')
          AND b.student_id IN (SELECT DISTINCT student_id FROM wb_week)
    """.format(asx=v("assessments")))

    return db, v, hdr_notes


def cur_term_id(db):
    row = db.execute("SELECT term_id FROM en_base WHERE is_current_flag "
                     "LIMIT 1").fetchone()
    return row[0] if row else None
