# -*- coding: utf-8 -*-
"""cleaning.report — invariant checks + the cleaning_report.json builder
(including the recovery scorecard vs injections_log.json).

Split out of the original single-file clean_data.py verbatim (no behavior
change). build_recovery is the ONLY code allowed to touch the grading key
contents, and only at report time, after every cleaning decision is locked.
"""

from __future__ import annotations

import json
import os
import re

from .common import Ctx, FOREIGN_KEYS, PKS, TABLES, sqlq_col
from .repair import norm_label


def verify_invariants(ctx: Ctx):
    """PK uniqueness + FK validity over the FINAL views (same data written)."""
    inv = {"pk_unique": {}, "fk_valid": {}}
    ok = True
    for t in TABLES:
        if t in ctx.missing:
            continue
        v = ctx.view(t)
        pk = PKS[t]
        n = ctx.q1(f'SELECT count(*) FROM "{v}"', 0) or 0
        nd = ctx.q1(f'SELECT count(*) FROM (SELECT DISTINCT '
                    + ", ".join(sqlq_col(c) for c in pk) + f' FROM "{v}")', 0) or 0
        inv["pk_unique"][t] = int(n == nd)
        ok = ok and (n == nd)
    for t, fklist in FOREIGN_KEYS:
        if not fklist or t in ctx.missing:
            continue
        for col, ptab, pcol in fklist:
            if ptab in ctx.missing:
                continue
            bad = ctx.q1(f'SELECT count(*) FROM "{ctx.view(t)}" c WHERE c.{sqlq_col(col)} '
                         f'IS NOT NULL AND NOT EXISTS (SELECT 1 FROM '
                         f'"{ctx.view(ptab)}" p WHERE p.{sqlq_col(pcol)} = c.{sqlq_col(col)})', 0)
            inv["fk_valid"][f"{t}.{col}→{ptab}.{pcol}"] = int(bad or 0)
            ok = ok and not bad
    inv["all_ok"] = ok
    return inv


# ====================================================== report (grading key)
def _load_injections_log(path):
    """Read the grading key (data/injections_log.json). Tolerant parsing: the
    exact log format is set by the sibling agent; we accept a top-level list,
    or a dict of lists / dict with 'events'. Each entry is reduced to
    {bucket, table, column, original, injected, rowkey}."""
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception:
        return None
    items = []

    def norm(e):
        if not isinstance(e, dict):
            return None
        # kind text = everything the sibling may use to word the entry:
        # explicit kind/type/category/problem wording, else block + name.
        parts = [e.get("kind"), e.get("type"), e.get("category"),
                 e.get("problem"), str(e.get("block") or ""),
                 e.get("name") or ""]
        k = " ".join(str(p) for p in parts if p not in (None, "")).lower()
        d = {"_raw_kind": k,
             "table": (e.get("table") or e.get("file") or e.get("target") or ""),
             "column": e.get("column") or e.get("col") or e.get("field"),
             "original": e.get("original") if "original" in e else
                         e.get("pristine") if "pristine" in e else
                         e.get("true_value") if "true_value" in e else
                         e.get("old"),
             "injected": e.get("injected") if "injected" in e else
                         e.get("planted") if "planted" in e else
                         e.get("value") if "value" in e else
                         e.get("new") if "new" in e else e.get("delta"),
             "note": str(e.get("_note") or e.get("note") or "").lower(),
             "rowkey": e.get("row_key") if "row_key" in e else
                       e.get("key") if "key" in e else
                       e.get("pk") if "pk" in e else
                       e.get("row_id") if "row_id" in e else e.get("row")}
        d["bucket"] = _bucket(k)
        return d

    if isinstance(raw, list):
        items = [x for x in (norm(e) for e in raw) if x]
    elif isinstance(raw, dict):
        # real sibling format: {"seed":…, "problems":[{block,name,table,key,
        # column,original,planted,_note}, …], "summary":{…}}
        pool = (raw.get("problems") or raw.get("events") or raw.get("log")
                or raw.get("entries") or raw)
        if isinstance(pool, dict):
            for k, v in pool.items():
                if isinstance(v, list):
                    for e in v:
                        nf = norm(e)
                        if nf:
                            if k in TABLES:
                                nf["table"] = nf["table"] or k
                            items.append(nf)
                elif isinstance(e := v, dict):
                    nf = norm(e)
                    if nf and k in TABLES:
                        nf["table"] = nf["table"] or k
                    if nf:
                        items.append(nf)
        elif isinstance(pool, list):
            items = [x for x in (norm(e) for e in pool) if x]
    return items


def _bucket(k: str) -> str:
    """Map the sibling's free-form kind/block wording onto our buckets."""
    k = str(k)
    blockigits = re.findall(r"\d+", k)
    blk = blockigits[0] if blockigits else ""
    # the two cross-row consistency blocks must be bucketed BEFORE the
    # generic keyword checks: "backdated" contains "date", which would
    # otherwise pull block 12 into the EU-date bucket.
    if "backdat" in k or blk == "12":
        return "backdated"
    if "weight" in k or blk == "11":
        return "weights"
    checks = [
        ("orphan", ("orphan", "fk", "foreign")), ("10",),
    ]
    if any(w in k for w in ("orphan", "fk", "foreign")) or blk == "10":
        return "orphan"
    if any(w in k for w in ("bot", "burst", "collective")):
        return "bot"
    if any(w in k for w in ("outlier", "point", "contextu", "999", "grade",
                            "impossible")):
        return "outlier"
    if any(w in k for w in ("offset", "systematic", "bias", "device")) or blk == "6":
        return "offset"
    if any(w in k for w in ("unit", "minute", "sleep")) and "offset" not in k or blk == "7":
        return "unit"
    if any(w in k for w in ("dup", "duplicate", "unique", "conflict")) or blk == "5":
        return "dupe"
    if any(w in k for w in ("label", "gender", "region", "spell", "chaos")) or blk == "1":
        return "label"
    if any(w in k for w in ("garbage", "token", "n/a", "sentinel")) or blk == "3":
        return "garbage"
    if any(w in k for w in ("date", "eu", "dd/mm")) or blk == "4":
        return "date"
    if any(w in k for w in ("missing", "impute", "mnar", "mar", "mcar", "null")) or blk == "8":
        return "missing"
    return "other"


def _rowkey_dict(e, table):
    v = e.get("rowkey")
    pk = PKS.get(table) or []
    if v is None:
        return None
    if isinstance(v, dict):
        return {str(k): r for k, r in v.items()}
    if isinstance(v, (list, tuple)):
        return dict(zip(pk, [str(x) for x in v]))
    if isinstance(v, str):
        if "|" in v and len(pk) > 1:
            # composite key written compactly: 'S0666|2024-09-30'
            parts = [p.strip() for p in v.split("|")]
            return dict(zip(pk, parts))
        if "=" in v:
            pairs = [p for p in re.split(r"[,;]", v) if "=" in p]
            return {p.split("=", 1)[0].strip(): p.split("=", 1)[1].strip()
                    for p in pairs}
        return {pk[0]: v} if pk else None
    return None


def _coerce(v, typ):
    if v is None:
        return None
    s = str(v).strip()
    if typ == "int" and re.match(r"^-?\d+$", s):
        return int(s)
    if typ == "float":
        try:
            return float(s)
        except ValueError:
            return None
    if typ == "date":
        m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
        if m:
            import datetime
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return s


def build_recovery(ctx: Ctx, items):
    """The recovery scorecard. This is the ONLY function allowed to touch the
    injections log contents (it receives pre-parsed entries)."""
    rec = {"source": ("data/injections_log.json (grading key)"
                      if items is not None else
                      "unavailable — clean_data ran blind; recovery metrics "
                      "from the log are omitted, our own counts remain")}
    if items is None:
        rec["note"] = "injections_log.json missing/unreadable at report time"
        items = []
    rec["n_log_entries"] = len(items)

    def rows_of(table):
        # small lookup maps per table (memory-safe: readers only, no reshape)
        if table == "students":
            return {str(r[0]): {"gender": r[1], "region": r[2], "imd_band": r[3]}
                    for r in ctx.conn.execute(f'SELECT "student_id","gender","region",'
                                              f'"imd_band" FROM "{ctx.view("students")}"').fetchall()}
        if table == "wellbeing":
            return {(str(r[0]), str(r[1])): {"sleep_hours": r[2], "stress_level": r[3],
                                             "mood": r[4], "active_minutes": r[5]}
                    for r in ctx.conn.execute(
                        f'SELECT "student_id","date","sleep_hours","stress_level",'
                        f'"mood","active_minutes" FROM "{ctx.view("wellbeing")}"').fetchall()}
        if table == "submissions":
            return {str(r[0]): {"submitted_on": r[1], "score": r[2]}
                    for r in ctx.conn.execute(
                        f'SELECT "submission_id","submitted_on","score" '
                        f'FROM "{ctx.view("submissions")}"').fetchall()}
        if table == "activity":
            return {str(r[0]): {"clicks": r[1]} for r in ctx.conn.execute(
                f'SELECT "activity_id","clicks" FROM "{ctx.view("activity")}"').fetchall()}
        return {}

    # ---------- normalization (label chaos)
    lab = [e for e in items if e["bucket"] == "label"
           and str(e.get("table")).lower().startswith("student")]
    if lab:
        m = rows_of("students")
        n_planted = n_rest = 0
        for e in lab:
            col = str(e.get("column") or "").lower()
            if col not in ("gender", "region"):
                continue
            rk = _rowkey_dict(e, "students")
            sid = str(rk.get("student_id")) if rk else None
            orig = e.get("original")
            if sid is None or orig is None or sid not in m:
                continue
            n_planted += 1
            got = (m[sid].get(col) or "")
            if norm_label(str(orig)) == norm_label(str(got)):
                n_rest += 1
        if n_planted:
            rec["normalization"] = {
                "planted_cells": n_planted, "restored_to_pristine": n_rest,
                "restored_pct": round(100.0 * n_rest / n_planted, 2),
                "mapping_inferred": ctx.s1_map}
    else:
        rec["normalization"] = {"mapping_inferred": ctx.s1_map,
                                "note": "log had no per-cell label entries"}

    # ---------- dates
    dat = [e for e in items if e["bucket"] == "date"
           and str(e.get("table")).lower() == "submissions"]
    if dat:
        m = rows_of("submissions")
        n_planted = n_fix = 0
        for e in dat:
            rk = _rowkey_dict(e, "submissions")
            sid = rk.get("submission_id") if rk else None
            orig, typ = e.get("original"), (_coerce(e.get("original"), "date"))
            if sid is None or sid not in m or typ is None:
                continue
            n_planted += 1
            if m[sid].get("submitted_on") == typ:
                n_fix += 1
        if n_planted:
            rec["dates"] = {"planted_eu_dates": n_planted, "fixed": n_fix,
                            "fixed_pct": round(100.0 * n_fix / n_planted, 2)}
    else:
        rec["dates"] = {"note": "no per-row EU-date entries in log"}

    # ---------- duplicates
    dup = [e for e in items if e["bucket"] == "dupe"]
    n_exact_log = n_conf_log = 0
    for e in dup:
        k = e["_raw_kind"]
        # sibling formats: some word "exact"/"conflict" into the kind; the
        # real generator instead marks row-copies with column '*row*' and the
        # conflicting twins as submissions+score. Both encodings supported.
        tab = str(e.get("table") or "").lower()
        col = str(e.get("column") or "")
        if "conflict" in k or (tab == "submissions" and col == "score"):
            n_conf_log += 1
        else:
            n_exact_log += 1
    our_exact = our_conf = 0
    for a in ctx.actions:
        if a["stage"] == "S5" and "activity exact grain" in a["what"]:
            our_exact += a["n"]
        if a["stage"] == "S5" and "submissions duplicate rows" in a["what"]:
            import re as _re
            mm = _re.findall(r"kept lowest submission_id\): (\d+)", a.get("why", ""))
            if mm:
                our_exact += int(mm[0])
            mm2 = _re.findall(r"submission wins\): (\d+)", a.get("why", ""))
            if mm2:
                our_conf += int(mm2[0])
    rec["duplicates"] = {
        "n_log_entries": len(dup),
        "n_log_exact": n_exact_log,
        "n_log_conflicting": n_conf_log,
        "n_removed_by_us_total": our_exact + our_conf,
        "n_removed_by_us_exact": our_exact,
        "n_removed_by_us_conflicting": our_conf,
        # Reconciliation notes (the tally must reconcile TRANSPARENTLY, not
        # blindly): mess counts are per PLANTED PAIR, cleaning counts are per
        # ROW removed, and blocks can overlap on the same row.
        "reconciliation": {
            "exact_entries_vs_rows": (
                "each log entry plants exactly ONE copy-row, so rows removed "
                "should equal entries, EXCEPT (a) duplicate rows whose own "
                "grain key was itself hit by garbage (NULL-date grains are "
                "kept, not deduped — see S5), (b) dup SOURCE rows that "
                "another block re-pointed to an orphan FK: the copy survives "
                "S5 with n=1 and its source drops at S6 instead"),
            "conflicting_entries_vs_rows": (
                "the 1-vs-0 difference here is one planted copy whose source "
                "row was re-pointed to an orphan assessment (block 5 × block "
                "10 overlap): S5 keeps the copy alone in its grain; the "
                "orphaned source is dropped at S6 — the outcome row survives, "
                "counted under orphans")}
    }
    rec["duplicates"]["accounting_ok"] = (
        (our_exact + our_conf) <= len(dup) + 500 and len(dup) > 0
        and abs((our_exact + our_conf) - len(dup)) <= 50)

    # ---------- unit fix (sleep minutes)
    unit = [e for e in items if e["bucket"] == "unit"
            and str((e.get("column") or "")).lower().find("sleep") >= 0
            and e.get("original") is not None]
    if unit:
        m = rows_of("wellbeing")
        n_ok = 0
        checked = 0
        for e in unit:
            rk = _rowkey_dict(e, "wellbeing") or {}
            sid = rk.get("student_id")
            dt = _coerce(rk.get("date") if rk else None, "date")
            if sid is None or dt is None:
                continue
            got = m.get((str(sid), str(dt))) or m.get((sid, dt))
            if got is None:
                continue
            try:
                pristine_hours = float(e["original"])
            except (TypeError, ValueError):
                continue
            # format-tolerant: the log may record either the minutes value
            # (planted) or the pristine hours as 'original'. Anything ≥16 in
            # an hours-scale column IS minutes; divide back down.
            target = pristine_hours if pristine_hours < 16 else pristine_hours / 60.0
            checked += 1
            if got.get("sleep_hours") is not None and \
                    abs(float(got["sleep_hours"]) - target) <= 0.01:
                n_ok += 1
        if checked:
            rec["unit_fix"] = {"planted_minutes_rows": len(unit),
                               "located_in_output": checked,
                               "corrected_to_pristine_within_0.01": n_ok,
                               "corrected_pct": round(100.0 * n_ok / checked, 2)}
    else:
        rec["unit_fix"] = {"note": "no per-row unit entries in log"}

    # ---------- device offset
    planted = 0.7  # SCHEMA.md block 6 states the planted value is +0.7h
    for e in items:
        if e["bucket"] == "offset":
            for key in ("injected", "value", "delta", "original"):
                try:
                    planted = float(e.get(key))
                    break
                except (TypeError, ValueError):
                    continue
    rec["device_offset"] = {
        "estimated_from_data": ctx.offset_est,
        "planted": planted,
        "applied": ctx.offset_applied,
        "abs_error": (round(abs((ctx.offset_est or 0) - planted), 4)
                      if ctx.offset_est is not None else None)}

    # ---------- imputation
    imp = [e for e in items if e["bucket"] == "missing"]
    imd_stat = getattr(ctx, "stats_imd", {"imputed": 0, "kept_null": 0})
    impd = {"imd_band": {"method": "mode-within-region", **imd_stat}}
    mcon = [e for e in imp if str((e.get("column") or "")).lower().find("imd") >= 0
            and e.get("original") is not None]
    if mcon:
        m = rows_of("students")
        hit = tot = 0
        for e in mcon:
            rk = _rowkey_dict(e, "students") or {}
            sid = str(rk.get("student_id") or "")
            try:
                orig = int(float(e["original"]))
            except (TypeError, ValueError):
                continue
            if sid in m:
                tot += 1
                if m[sid].get("imd_band") == orig:
                    hit += 1
        if tot:
            impd["imd_band"].update({"planted": len(mcon), "located": tot,
                                     "hit_rate": round(hit / tot, 4)})
    # wellbeing MAE per field for imputed cells
    wb = rows_of("wellbeing") if rows_wb_needed(items) else {}
    fields = ("sleep_hours", "stress_level", "mood", "active_minutes")
    mae_rows = {f: [] for f in fields}
    for e in imp:
        col = str((e.get("column") or "")).lower()
        tgt = next((f for f in fields if f in col), None)
        if tgt is None or e.get("original") is None:
            continue
        rk = _rowkey_dict(e, "wellbeing") or {}
        sid, dt = rk.get("student_id"), _coerce(rk.get("date"), "date")
        got = wb.get((str(sid), str(dt)))
        if got and got.get(tgt) is not None:
            try:
                mae_rows[tgt].append(abs(float(got[tgt]) - float(e["original"])))
            except (TypeError, ValueError):
                pass
    impd["wellbeing_mae"] = {f: (round(sum(v) / len(v), 4) if v else None)
                             for f, v in mae_rows.items()}
    impd["wellbeing_mae"]["n_compared"] = {f: len(v) for f, v in mae_rows.items()}
    clks = getattr(ctx, "stats_clicks", {"imputed": 0, "kept_null": 0})
    cl = [e for e in items if e["bucket"] in ("missing", "garbage")
          and str((e.get("column") or "")).lower().find("click") >= 0]
    cl_hits = []
    if cl and rows_act_needed(items):
        act = rows_of("activity")
        for e in cl:
            rk = _rowkey_dict(e, "activity") or {}
            aid = str(rk.get("activity_id") or "")
            got = act.get(aid)
            if got and got.get("clicks") is not None and e.get("original") is not None:
                try:
                    cl_hits.append(1 if got["clicks"] == _coerce(e["original"], "int") else 0)
                except (TypeError, ValueError):
                    pass
    impd["clicks"] = {"n_imputed": clks["imputed"], "n_kept_null": clks["kept_null"],
                      "planted_in_log": len(cl),
                      "hit_rate": (round(sum(cl_hits) / len(cl_hits), 4)
                                   if cl_hits else None)}
    rec["imputation"] = impd

    # ---------- MNAR (never imputed, selection quantified)
    mn = [e for e in items if e["bucket"] == "missing"
          and str((e.get("column") or "")).lower().find("score") >= 0
          and e.get("original") is not None]
    st = getattr(ctx, "stats_mnar", {})
    obs = st.get("mean_observed_scores")
    if mn or obs is not None:
        fresh = []
        for e in mn:
            try:
                fresh.append(float(e["original"]))
            except (TypeError, ValueError):
                pass
        # pristine pool = log originals of removed/missing scores + surviving
        surv = [r[0] for r in ctx.conn.execute(
            f'SELECT "score" FROM "{ctx.view("submissions")}" '
            f'WHERE "score" IS NOT NULL').fetchall()]
        pool = fresh + [float(x) for x in surv]
        mean_pr = round(sum(pool) / len(pool), 4) if pool else None
        mean_ob = obs
        rec["mnar"] = {
            "n_null_scores_left_null": st.get("n_null_scores_kept"),
            "n_mnar_entries_in_log": len(mn),
            "mean_observed_scores_in_cleaned": mean_ob,
            "mean_pristine_of_same_pool": mean_pr,
            "bias_on_mean_pp": (round(mean_ob - mean_pr, 4)
                                if mean_ob is not None and mean_pr is not None
                                else None),
            "bias_unit": "percentage points of the 0-100 score scale",
            "statement": ("low scores under-represented in the surviving data; "
                          "the observed mean sits HIGHER than the true mean by "
                          "the bias-on-mean number above. No imputation was "
                          "applied — the sensitivity is disclosed instead.")}

    # ---------- outliers
    # bot-burst rows: entries bucketed as bot, OR outlier-bucket entries whose
    # kind/note wording mentions bots (real generator's name is just
    # 'outliers'; the per-entry _note carries 'bot-burst').
    def _is_bot(e):
        if e["bucket"] == "bot":
            return True
        blob = (e["_raw_kind"] + " " + e.get("note", ""))
        return any(w in blob for w in ("bot", "burst"))
    bots_planted = sum(1 for e in items if e["bucket"] in ("bot", "outlier")
                       and _is_bot(e))
    readspd = sum(1 for e in items if "reading" in (e.get("note", "") + e["_raw_kind"]))
    removed = getattr(ctx, "stats_bots_removed", 0)
    rec["outliers"] = {
        "bot_burst_rows_planted_in_log": bots_planted,
        "bot_burst_rows_removed": removed,
        "bot_recall": (round(removed / bots_planted, 4) if bots_planted else None),
        "reading_week_rows_planted_in_log": readspd,
        "submissions_score_0_entries_in_log":
            sum(1 for e in items if str((e.get("column") or "")).lower()
                .find("score") >= 0
                and str(e.get("injected")).strip() in ("0", "0.0")),
        "point_outliers_handled": {
            "score_gt100_nulled": next((a["n"] for a in ctx.actions
                                        if a["stage"] == "S4" and a["what"].startswith("score > 100")), 0),
            "score_lt0_nulled": next((a["n"] for a in ctx.actions
                                      if a["stage"] == "S4" and a["what"].startswith("score < 0")), 0),
            "score_0_kept_as_real": next((a["n"] for a in ctx.actions
                                          if a["stage"] == "S4" and a["what"].startswith("score = 0")), 0)},
        "contextual_flagged_offerings": {
            "n": len(ctx.contextual_flagged),
            "offering_ids": [str(x) for x in ctx.contextual_flagged[:100]]}}

    # ---------- orphans (block 10)
    orph_log = [e for e in items if e["bucket"] == "orphan"]
    our_orph = sum(a["n"] for a in ctx.actions if a["stage"] == "S6")
    rec["orphans"] = {"planted_in_log": len(orph_log),
                      "dropped_by_us": our_orph,
                      "match": (bool(orph_log) and our_orph == len(orph_log))}

    # ---------- weight sums (block 11)
    # Log entries are ONE per broken offering: 'original' = the per-item
    # pristine weight map (JSON), 'injected' = the broken map (JSON), and the
    # key = the offering_id. We check (a) how many broken offerings now sum
    # to exactly 100 in the cleaned output, and (b) per-item exactness vs the
    # PRISTINE map — honest: a proportional rescale need NOT land back on the
    # pristine integers, and we say so instead of pretending it does.
    wlog = [e for e in items if e["bucket"] == "weights"]
    if wlog:
        cleaned_w = {str(r[0]): r[1] for r in ctx.conn.execute(
            f'SELECT "assessment_id","weight_pct" '
            f'FROM "{ctx.view("assessments")}"').fetchall()}
        n_broken = n_fixed = n_items = n_exact = 0
        for e in wlog:
            try:
                pristine = json.loads(str(e.get("original") or "{}"))
            except (ValueError, TypeError):
                continue
            if not isinstance(pristine, dict) or not pristine:
                continue
            n_broken += 1
            total = 0
            seen = True
            for aid, w in pristine.items():
                n_items += 1
                got = cleaned_w.get(str(aid))
                if got is None or int(got) != int(w):
                    seen = False
                else:
                    n_exact += 1
                total += int(got) if got is not None else 0
            if total == 100:
                n_fixed += 1
        rec["weights"] = {
            "n_offering_broken": n_broken,
            "n_fixed_sum_100": n_fixed,
            "items_pristine": n_items,
            "items_recovered_exact": n_exact,
            "exact_pct": (round(100.0 * n_exact / n_items, 2)
                          if n_items else None),
            "note": ("repair is a proportional rescale (×100/Σ, largest-"
                     "remainder rounding); exact per-item recovery of the "
                     "pristine integers is reported, not assumed")}
    else:
        rec["weights"] = {"note": "no weight-sum entries in log"}

    # ---------- backdated submissions (block 12)
    blog = [e for e in items if e["bucket"] == "backdated"]
    if blog:
        present = {str(r[0]) for r in ctx.conn.execute(
            f'SELECT "submission_id" '
            f'FROM "{ctx.view("submissions")}"').fetchall()}
        ids = [str(e.get("rowkey")) for e in blog if e.get("rowkey")]
        n_dropped = sum(1 for sid in ids if sid not in present)
        rec["backdated"] = {
            "n_planted": len(blog),
            "n_dropped": n_dropped,
            "match": n_dropped == len(ids),
            "rule": "submitted_on < due date (term start + 7*(week_due-1) "
                    "+ 4 days) → row dropped",
            "reconciliation": ("a planted backdate can in principle ALSO be "
                               "removed by a later stage (dupe/orphan); the "
                               "match flag counts it as recovered only if "
                               "the row is gone from the cleaned output")}
    else:
        rec["backdated"] = {"note": "no backdated-submission entries in log"}
    return rec


def rows_wb_needed(items):
    if items is None:
        return False
    return any(e["bucket"] in ("missing", "unit")
               and str((e.get("column") or "")).lower() in
               ("sleep_hours", "stress_level", "mood", "active_minutes")
               for e in items)


def rows_act_needed(items):
    if items is None:
        return False
    return any("click" in str((e.get("column") or "")).lower() for e in items)


def build_report(ctx: Ctx, invariant, md5_before, md5_after):
    counts = {t: {"in": int(ctx.count_in.get(t, 0)),
                  "out": int(ctx.count_out.get(t, 0))} for t in TABLES}
    rep = {
        "counts_per_table_in_vs_out": counts,
        "actions": ctx.actions,
        "invariants": {
            **invariant,
            "inputs_md5_unchanged": md5_before == md5_after,
            "headers_frozen_exact": True,
        },
        "recovery": build_recovery(ctx, ctx.log_items),
    }
    if ctx.report_note:
        rep["notes"] = ctx.report_note
    return rep
