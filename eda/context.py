"""eda.context — small aggregates pulled from duckdb for the C sections."""


def build_ctx(db):
    """Pulls the small aggregates C needs out of duckdb (fixed order)."""
    db.execute("""
        CREATE TEMP TABLE en_feat AS
        SELECT b.enrollment_id, b.term_id, b.offering_id, b.is_current_flag,
               b.final_result AS result, b.prior_gpa,
               m.wmark, m.mean_score, m.n_scored, hh.held_total AS held,
               CASE WHEN atx.n_att_rows > 0 AND hh.held_total > 0
                    THEN 1.0 * atx.attended / hh.held_total END AS att_rate,
               CASE WHEN ck.days > 0 THEN 1.0 * ck.clicks_sum / ck.days END
                    AS click_avg
        FROM en_base b
        LEFT JOIN en_marks  m USING(enrollment_id)
        LEFT JOIN held_offer hh USING(offering_id)
        LEFT JOIN en_att    atx USING(enrollment_id)
        LEFT JOIN en_clicks ck USING(enrollment_id)
    """)
    cols = ("enrollment_id", "term_id", "offering_id", "is_current", "result",
            "prior_gpa", "wmark", "mean_score", "n_scored", "held",
            "att_rate", "click_avg")
    en_feat = [dict(zip(cols, row)) for row in db.execute(
        "SELECT enrollment_id, term_id, offering_id, is_current_flag, result, "
        "prior_gpa, wmark, mean_score, n_scored, held, att_rate, click_avg "
        "FROM en_feat ORDER BY enrollment_id").fetchall()]
    for x in en_feat:  # completed = has a final outcome (non-current terms)
        x["completed"] = x["result"] is not None

    en_rows = {x["enrollment_id"]: {"term": x["term_id"], "offering": x["offering_id"],
                                    "completed": not x["is_current"]}
               for x in en_feat}

    items_by_en, clicks_week_by_en, att_week_by_en = {}, {}, {}
    # ties within a week (e.g. assignment vs midterm both due wk 6) get a fixed
    # order via assessment_type, then weight — keeps C3's "last graded" stable
    for en, w, s, wt in db.execute(
            "SELECT enrollment_id, week_due, score, weight FROM items "
            "ORDER BY enrollment_id, week_due, assessment_type, weight").fetchall():
        items_by_en.setdefault(en, []).append((int(w), s, wt))
    for en, w, c in db.execute(
            "SELECT enrollment_id, w, clicks FROM clicks_week "
            "ORDER BY enrollment_id, w").fetchall():
        clicks_week_by_en.setdefault(en, {})[int(w)] = c
    for en, w, a in db.execute(
            "SELECT enrollment_id, w, attended FROM att_week "
            "ORDER BY enrollment_id, w").fetchall():
        att_week_by_en.setdefault(en, {})[int(w)] = a
    held_by_offer_week = {}
    for off, w, n in db.execute(
            "SELECT offering_id, week, n_held FROM held_offer_week "
            "ORDER BY offering_id, week").fetchall():
        held_by_offer_week.setdefault(off, {})[int(w)] = n
    # IMD band per enrollment (for the fairness slice in section_C5)
    imd_by_en = {en: (int(b) if b is not None else None) for en, b in db.execute(
        "SELECT enrollment_id, try_cast(imd_band AS INT) FROM en_base "
        "WHERE try_cast(imd_band AS INT) IS NOT NULL").fetchall()}

    return {"en_feat": en_feat, "en_rows": en_rows, "items_by_en": items_by_en,
            "clicks_week_by_en": clicks_week_by_en,
            "att_week_by_en": att_week_by_en,
            "held_by_offer_week": held_by_offer_week,
            "imd_by_en": imd_by_en}
