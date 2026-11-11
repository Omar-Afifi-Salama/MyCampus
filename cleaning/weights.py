# -*- coding: utf-8 -*-
"""cleaning.weights — S4b assessment-weight repair and S4c backdated
submissions. Two honest rules for the two validity blocks (11-12) that break
CROSS-ROW consistency instead of single cells:

  S4b (block 11): per offering, Σ weight_pct must be 100. Any offering whose
      weights don't sum to 100 is rescaled proportionally (× 100/Σ) so the
      vector sums to exactly 100 again, with largest-remainder rounding to
      the original integer precision (deterministic ties: lowest
      assessment_id gets the unit). No ground truth is assumed — we cannot
      know the FINAL exam alone took the −8, so the repair is symmetrical.

  S4c (block 12): a submission dated BEFORE its assessment's due date is
      impossible (a hand-in cannot precede its own assignment), so the row
      is DROPPED, counted, and explained. Due date mirrors the generator's
      Friday convention exactly: term start + 7*(week_due-1) + 4 days.
"""

from __future__ import annotations

import math

from .common import Ctx, HEADERS, sqlq, sqlq_col


# ==================================================== S4b weight-sum repair
def stage_S4b(ctx: Ctx):
    """Rescale every offering whose Σ weight_pct ≠ 100 back to exactly 100."""
    print("S4b · assessment weight repair (weights)")
    if "assessments" in ctx.missing:
        ctx.log("S4b", "assessments missing — nothing to repair", 0)
        return ctx
    src = ctx.view("assessments")
    sums = ctx.conn.execute(
        f'SELECT "offering_id", sum("weight_pct"), count("weight_pct") '
        f'FROM "{src}" GROUP BY 1').fetchall()
    broken = sorted((o, int(s)) for o, s, n in sums
                    if s is not None and n > 0 and int(s) != 100)
    if not broken:
        ctx.log("S4b", "weights rescaled to 100 (n offerings)", 0,
                "every offering's weight vector already sums to 100")
        return ctx

    fix_rows, detail, n_items_changed = [], {}, 0
    for oid, total in broken:
        rows = ctx.conn.execute(
            f'SELECT "assessment_id", "weight_pct" FROM "{src}" '
            f'WHERE "offering_id" = {sqlq(oid)} AND "weight_pct" IS NOT NULL '
            f'ORDER BY "assessment_id"').fetchall()
        target = [float(w) * 100.0 / total for _, w in rows]
        floors = [int(math.floor(x)) for x in target]
        deficit = 100 - sum(floors)          # ≥ 0 because Σ target = 100
        # largest-remainder: +1 to the biggest fractional parts, ties -> the
        # LOWEST assessment_id (rows are already ordered by assessment_id)
        order = sorted(range(len(rows)),
                       key=lambda j: (-(target[j] - floors[j]), rows[j][0]))
        for j in order[:max(0, min(deficit, len(rows)))]:
            floors[j] += 1
        changed = [(aid, nw) for (aid, old), nw in zip(rows, floors)
                   if nw != int(old)]
        n_items_changed += len(changed)
        for aid, nw in changed:
            fix_rows.append((aid, nw))
        detail[oid] = {"raw_sum": total,
                       "raw_weights": {aid: int(w) for aid, w in rows},
                       "cleaned_weights": {aid: nw for (aid, _), nw in
                                           zip(rows, floors)}}
    # apply through a temp fix-table + LEFT JOIN (deterministic; untouched
    # offerings pass through byte-identical values)
    ctx.conn.execute(
        'CREATE OR REPLACE TEMP TABLE "s4b_fix"('
        '"assessment_id" VARCHAR, "weight_new" BIGINT)')
    for aid, nw in fix_rows:
        ctx.conn.execute('INSERT INTO "s4b_fix" VALUES (?, ?)', [aid, nw])
    cols = []
    for c in HEADERS["assessments"]:
        q = sqlq_col(c)
        if c == "weight_pct":
            cols.append(f'coalesce(f."weight_new", a.{q}) AS {q}')
        else:
            cols.append(f'a.{q}')
    ctx.conn.execute(
        f'CREATE OR REPLACE VIEW "s4b_assessments" AS SELECT {", ".join(cols)} '
        f'FROM "{src}" a LEFT JOIN "s4b_fix" f '
        f'ON f."assessment_id" = a."assessment_id"')
    ctx.views["assessments"] = "s4b_assessments"

    n_still = ctx.q1(
        f'SELECT count(*) FROM (SELECT "offering_id" FROM '
        f'"{ctx.views["assessments"]}" GROUP BY 1 '
        f'HAVING sum("weight_pct") IS NOT NULL AND sum("weight_pct") <> 100)',
        0) or 0
    ctx.stats_weights = {"n_offering_broken": len(broken), "n_fixed":
                         len(broken) - int(n_still), "offerings": detail}
    ctx.log("S4b", "weights rescaled to 100 (n offerings)", len(broken),
            f"Σweight_pct was {', '.join(str(t) for _, t in broken)} — each "
            f"vector rescaled ×100/Σ with largest-remainder rounding to the "
            f"original integer precision ({n_items_changed} items rewritten); "
            "no ground truth assumed: the repair is symmetrical across items")
    return ctx


# ================================================= S4c backdated submissions
def stage_S4c(ctx: Ctx):
    """Drop submissions whose submitted_on precedes the assessment's due
    date — an impossible date sequence (block 12). Due date = term start +
    7*(week_due-1) + 4 days (Friday of week_due, the generator's convention).
    Rows whose parent chain is broken keep their S6 appointment instead."""
    print("S4c · backdated submissions (date-sequence)")
    if "submissions" in ctx.missing or "assessments" in ctx.missing \
            or "course_offerings" in ctx.missing or "terms" in ctx.missing:
        ctx.log("S4c", "parent tables missing — nothing to check", 0)
        return ctx
    src = ctx.view("submissions")
    av, ov, tv = ctx.view("assessments"), ctx.view("course_offerings"), \
        ctx.view("terms")
    due = ('(t."start_date" + CAST(7 * (a."week_due" - 1) + 4 AS INTEGER))')
    n_bad = ctx.q1(
        f'SELECT count(*) FROM "{src}" s '
        f'JOIN "{av}" a ON a."assessment_id" = s."assessment_id" '
        f'JOIN "{ov}" o ON o."offering_id" = a."offering_id" '
        f'JOIN "{tv}" t ON t."term_id" = o."term_id" '
        f'WHERE s."submitted_on" IS NOT NULL AND a."week_due" IS NOT NULL '
        f'AND t."start_date" IS NOT NULL '
        f'AND s."submitted_on" < {due}', 0) or 0
    cols = [f's.{sqlq_col(c)}' for c in HEADERS["submissions"]]
    ctx.conn.execute(
        f'CREATE OR REPLACE VIEW "s4c_submissions" AS '
        f'SELECT {", ".join(cols)} FROM "{src}" s '
        f'LEFT JOIN "{av}" a ON a."assessment_id" = s."assessment_id" '
        f'LEFT JOIN "{ov}" o ON o."offering_id" = a."offering_id" '
        f'LEFT JOIN "{tv}" t ON t."term_id" = o."term_id" '
        f'WHERE a."assessment_id" IS NULL OR o."offering_id" IS NULL '
        f'OR t."term_id" IS NULL OR s."submitted_on" IS NULL '
        f'OR a."week_due" IS NULL OR t."start_date" IS NULL '
        f'OR s."submitted_on" >= {due}')
    ctx.views["submissions"] = "s4c_submissions"
    ctx.stats_backdated_dropped = int(n_bad)
    ctx.log("S4c", "backdated submissions dropped (submitted before the "
            "assessment's due date)", int(n_bad),
            "due date = term start + 7*(week_due-1) + 4 days (Friday of "
            "week_due, the generator's convention); a hand-in dated 10 days "
            "before its own due WEEK is impossible, so the row is dropped "
            "rather than repaired into fiction")
    return ctx
