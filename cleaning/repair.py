# -*- coding: utf-8 -*-
"""cleaning.repair — S1 label chaos, S2 garbage cells, S3 EU dates, S4 ranges.

Split out of the original single-file clean_data.py verbatim (no behavior
change). The label-clustering helpers (canon_by_fold / canon_gender, plus the
deprecated canon_from_freq they superseded) live here with the stages that
use them — their docstrings are the audit history and stay untouched.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict

from .common import (Ctx, GARBAGE_TOKENS, HEADERS, TABLES, TYPES,
                     eu_count_sql, eu_date_expr, garb_typed_expr,
                     is_garbage_sql, sqlq, sqlq_col)


# ------------------------------------------------------------------ helpers
def de_accent(s: str) -> str:
    """Umlaut expansion so 'Baden-Württemberg' ~ 'Baden-Wuerttemberg'."""
    if s is None:
        return ""
    return (s.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
             .replace("ß", "ss").replace("Ä", "Ae").replace("Ö", "Oe")
             .replace("Ü", "Ue"))


def norm_label(s: str) -> str:
    """Lowercase, accent-expanded, alphanumeric-only key for fuzzy grouping."""
    return re.sub(r"[^a-z0-9]", "", de_accent((s or "").lower()))


def lev_ratio(a: str, b: str) -> float:
    """Classic edit-distance ratio; inputs short so O(len*len) is fine."""
    a, b = a or "", b or ""
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if la == 0 or lb == 0:
        return 0.0
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1,
                         prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return 1.0 - prev[lb] / max(la, lb)


def is_abbrev(short: str, long_word: str) -> bool:
    """'NRW' ⊂ 'nordrheinwestfalen' as a subsequence; capped to avoid
    false positives (abbr must be ≤ half of the long form, ≥2 chars)."""
    if not short or not long_word:
        return False
    if not (2 <= len(short) <= max(2, len(long_word) // 2)):
        return False
    it = iter(long_word)
    return all(ch in it for ch in short)


def similar_label(a: str, b: str) -> bool:
    """Decide two label variants belong to the SAME entity:
       exact-normalised equality, typo-ratio ≥0.75, or abbreviation (⊆)."""
    na, nb = norm_label(a), norm_label(b)
    if na == nb:
        return True
    if abs(len(na) - len(nb)) <= 3 and lev_ratio(na, nb) >= 0.75:
        return True
    if len(na) <= len(nb) // 2 and is_abbrev(na, nb):
        return True
    if len(nb) <= len(na) // 2 and is_abbrev(nb, na):
        return True
    return False


def canon_by_fold(counts) -> dict:
    """Infer the canonical spelling per label group from frequency alone
    (mess plan block 1 says: no ground truth, just variant chaos).
    Grouping rule: FOLD identity ONLY — lowercase, hyphens/underscores become
    spaces, whitespace collapsed. 'South-East', 'SOUTH EAST' and 'south east'
    therefore share one group, but different places never merge by accident:
    'North West' and 'South West' differ by a WORD, and fuzzy edit-distance
    ≥0.75 wrongly merged them in the pipeline's first full run (a data
    corruption we caught in audit and fixed). canonical(group) = the MOST
    FREQUENT raw variant (ties: shortest, then lexicographic)."""
    groups = defaultdict(list)
    for val, cnt in counts.items():
        v = str(val)
        fold = " ".join(v.lower().replace("-", " ").replace("_", " ").split())
        groups[fold].append((v, cnt))
    mapping = {}
    for members in groups.values():
        canon = sorted(members, key=lambda kv: (-kv[1], len(str(kv[0])), str(kv[0])))[0][0]
        for val, _ in members:
            mapping[val] = canon
    return mapping


def canon_from_freq(counts) -> dict:
    """DEPRECATED (kept for history): fuzzy clustering by edit-ratio/abbreviation.
    Superseded by canon_by_fold after the audit caught it merging 'North West'
    with 'South West'. Do not use for region repair."""
    items = sorted(counts.items(), key=lambda kv: (-kv[1], len(str(kv[0])), str(kv[0])))
    mapping = {}
    clusters = []
    for val, cnt in items:
        placed = False
        for cl in clusters:
            if similar_label(cl[0][0], val):
                cl.append((val, cnt))
                placed = True
                break
        if not placed:
            clusters.append([(val, cnt)])
    for cl in clusters:
        canon = sorted(cl, key=lambda kv: (-kv[1], len(str(kv[0])), str(kv[0])))[0][0]
        for val, _ in cl:
            mapping[val] = canon
    return mapping


def canon_gender(counts) -> dict:
    """Same freq rule as canon_from_freq BUT the clusters are constrained to
    first-letter groups in the pristine domain {M, F, W} (SCHEMA mess plan
    says labels are F/M/W variants). Anything outside those letters is left
    untouched — we do not invent categories the generator never had."""
    buckets = defaultdict(list)
    for val, cnt in counts.items():
        s = (val or "").strip()
        first = s[:1].upper()
        if first in ("M", "F", "W"):
            buckets[first].append((s, cnt))
    mapping = {}
    for letter, members in buckets.items():
        canon = sorted(members, key=lambda kv: (-kv[1], len(str(kv[0])), str(kv[0])))[0][0]
        for s, _ in members:
            mapping[s] = canon
    return mapping


def mode_lowest_tie(values) -> int | None:
    """Most frequent value; ties → SMALLEST (deterministic, documented)."""
    c = Counter(v for v in values if v is not None)
    if not c:
        return None
    best = max(c.values())
    return min(v for v, n in c.items() if n == best)


# ============================================================ S1 label chaos
def stage_S1(ctx: Ctx):
    """Normalize gender / region spellings to canonical sets. The canonical
    spelling is INFERRED from frequency (this file has no ground truth):
    canonical = the most frequent variant of each spelling cluster; ties →
    shortest, then lexicographic. Documented mapping emitted to the report."""
    print("S1 · label chaos (gender / region spellings)")
    if "students" in ctx.missing:
        ctx.log("S1", "students missing — nothing to normalize", 0)
        return ctx
    # raw frequencies (garbage token rows are screened out of clusters)
    gender_counts_raw = dict(ctx.conn.execute(
        f'SELECT "gender", count(*) FROM "raw_students" '
        f'WHERE NOT {is_garbage_sql("gender")} GROUP BY 1').fetchall())
    gender_counts = {k: v for k, v in gender_counts_raw.items()}  # raw spelling counts
    region_counts = dict(ctx.conn.execute(
        f'SELECT trim("region"), count(*) FROM "raw_students" '
        f'WHERE NOT {is_garbage_sql("region")} GROUP BY 1').fetchall())
    # gender cluster rule folds 'm'/'MisleadingToUppercase' FIRST LETTER ONLY;
    # the cluster keeps RAW spellings so the mapping writes back exactly what
    # was inferred from the file.
    gender_map = canon_gender(gender_counts_raw)
    region_map = canon_by_fold(region_counts)   # fold-identity ONLY (see fn doc)
    ctx.s1_map = {"gender": gender_map, "region": region_map}

    n_gender_fixed = sum(c for v, c in gender_counts.items() if gender_map.get(v, v) != v)
    n_region_fixed = sum(c for v, c in region_counts.items() if region_map.get(v, v) != v)
    n_garb = ctx.q1(
        f'SELECT count(*) FILTER (WHERE NOT ("gender" IS NULL) AND {is_garbage_sql("gender")}) '
        f'+ count(*) FILTER (WHERE NOT ("region" IS NULL) AND {is_garbage_sql("region")}) '
        f'FROM "raw_students"', 0)

    # build the normalized students view from RAW strings (label repair is
    # deliberately BEFORE any numeric casting, per S0 contract)
    def label_case(col: str, mapping: dict) -> str:
        steps = [f'WHEN {is_garbage_sql(col)} THEN NULL']
        for v in sorted(mapping):
            if mapping[v] != v:
                steps.append(f'WHEN {col} = {sqlq(v)} THEN trim({sqlq(mapping[v])})')
        steps.append(f'ELSE trim({col}) END')
        return f'CASE {" ".join(steps)}'

    rows = []
    cols = HEADERS["students"]
    for c in cols:
        if c == "gender":
            rows.append(f'{label_case("gender", gender_map)} AS "gender"')
        elif c == "region":
            rows.append(f'{label_case("region", region_map)} AS "region"')
        else:
            rows.append(f'"{c}"')
    ctx.conn.execute(f'CREATE OR REPLACE VIEW "s1_students" AS '
                     f'SELECT {", ".join(rows)} FROM "raw_students"')
    ctx.views["students"] = "s1_students"

    ctx.log("S1", "gender variants re-coded (cells whose spelling changed)",
            n_gender_fixed, "canonical = most frequent variant; inferred mapping: "
            + json.dumps(gender_map, sort_keys=True))
    ctx.log("S1", "region variants re-coded (cells whose spelling changed)",
            n_region_fixed, "canonical = most frequent variant; inferred mapping: "
            + json.dumps(region_map, sort_keys=True))
    ctx.log("S1", "garbage-token label cells nulled", n_garb,
            "'', 'n/a', '-', 'NULL' in label columns are not spellings, they are missing")
    return ctx


# =========================================================== S2 garbage cells
def stage_S2(ctx: Ctx):
    """Map "", "n/a", "-", "NULL" (case-insensitive) → NULL BEFORE any numeric
    parse; count per table. These become REAL NULLs that S9 deals with."""
    print("S2 · garbage cells → NULL")
    toks_s1 = ",".join(sqlq(t) for t in GARBAGE_TOKENS)  # for raw_students screen
    for t in TABLES:
        src = ctx.view(t)
        cols_out, cols_ref = [], []
        for c in HEADERS[t]:
            typ = TYPES[t].get(c)
            q = sqlq_col(c)
            if t == "students" and c in ("gender", "region"):
                cols_out.append(f'"{c}"')          # already normalized by S1
            else:
                cols_out.append(garb_typed_expr(q, typ) + f' AS {q}')
            cols_ref.append(q)
        # count garbage cells across the columns being handled here, split
        # HONESTLY: planted garbage TOKENS vs structural empty cells.
        checks = " + ".join(
            f'CASE WHEN {is_garbage_sql(q)} THEN 1 ELSE 0 END' for q in cols_ref)
        n = ctx.q1(f'SELECT coalesce(sum({checks}),0) FROM "{src}"', 0) or 0
        tok_checks = " + ".join(
            f'CASE WHEN {q} IS NOT NULL AND lower(trim({q})) IN '
            f'({",".join(sqlq(t) for t in GARBAGE_TOKENS)}) THEN 1 ELSE 0 END'
            for q in cols_ref)
        n_tok = ctx.q1(f'SELECT coalesce(sum({tok_checks}),0) FROM "{src}"', 0) or 0
        if t == "students":
            # gender/region tokens already counted at S1 on raw_students
            extra_tok = ctx.q1(
                f'SELECT sum(CASE WHEN "gender" IS NOT NULL AND lower(trim("gender")) '
                f'IN ({toks_s1}) THEN 1 ELSE 0 END + '
                f'CASE WHEN "region" IS NOT NULL AND lower(trim("region")) '
                f'IN ({toks_s1}) THEN 1 ELSE 0 END) '
                f'FROM "raw_students"', 0) or 0
            extra = ctx.q1(
                f'SELECT sum(CASE WHEN {is_garbage_sql("gender")} THEN 1 ELSE 0 END '
                f'+ CASE WHEN {is_garbage_sql("region")} THEN 1 ELSE 0 END) '
                f'FROM "raw_students"', 0) or 0
            n += extra
            n_tok += extra_tok
        new_view = f"s2_{t}"
        ctx.conn.execute(f'CREATE OR REPLACE VIEW "{new_view}" AS '
                         f'SELECT {", ".join(cols_out)} FROM "{src}"')
        ctx.views[t] = new_view
        n_struct = int(n) - int(n_tok)
        ctx.log("S2", f"garbage TOKENS nulled ({t})", int(n_tok),
                "'n/a', '-', 'NULL' (case-insensitive) are planted garbage — "
                "removed BEFORE casting (audit fix: structural empties must "
                "not be double-counted as repairs)")
        if n_struct:
            ctx.log("S2", f"structural empty cells kept NULL ({t})", int(n_struct),
                    "honest NULLs the business itself carries (results not yet "
                    "out, opt-outs) — NOT counted as cleaning work")
    return ctx


# ================================================================ S3 EU dates
def stage_S3(ctx: Ctx):
    """DD/MM/YYYY in any date column: detect (regex, day>12 proves EU), then
    rewrite the format ISO. ISO dates pass untouched; unknown garbage is
    already NULL from S2."""
    print("S3 · EU dates → ISO")
    for t in TABLES:
        date_cols = [c for c, typ in TYPES[t].items() if typ == "date"]
        if not date_cols or t in ctx.missing:
            continue
        src = ctx.view(t)
        cols = []
        eu_total, evidence_total = 0, 0
        for c in HEADERS[t]:
            q = sqlq_col(c)
            if c in date_cols:
                eu, ev = ctx.conn.execute(eu_count_sql(q).replace("{view}", f'"{src}"')).fetchone()
                eu_total += eu or 0
                evidence_total += ev or 0
                if eu:
                    ctx.log("S3", f"EU-format dates found in {t}.{c}", int(eu),
                            f"day>12 evidence in subset: {ev} — the format is "
                            "certainly DD/MM/YYYY for this column")
                cols.append(eu_date_expr(q) + f' AS {q}')
            else:
                cols.append(f'{q}')
        ctx.conn.execute(f'CREATE OR REPLACE VIEW "s3_{t}" AS '
                         f'SELECT {", ".join(cols)} FROM "{src}"')
        ctx.views[t] = f"s3_{t}"
        if eu_total:
            ctx.log("S3", "EU dates rewritten to ISO", int(eu_total))
            ctx.log("S3", "EU-format evidence rows (day>12 before rewrite) seen",
                    int(evidence_total),
                    "DETECTION rule: a DD field that can only be a day proves "
                    "the format; the WHOLE column subset is then rewritten")
    return ctx


# ================================================================ S4 ranges
def stage_S4(ctx: Ctx):
    """Range/validity rules.
    Justification kept in-line (the student defends this by reading aloud:
    a 999 score is a DEFECT, not low performance — it cannot be a real grade,
    so we null it; a 0 score IS possible (handed in nothing / total failure),
    so we KEEP it and let S10/report treat it as a tail value, not erase it.)"""
    print("S4 · range / validity")
    # students.prior_gpa > 4 → NULL (imputed later at S9 as MAR-style)
    if "students" not in ctx.missing:
        src = ctx.view("students")
        n = ctx.q1(f'SELECT count(*) FROM "{src}" WHERE "prior_gpa" > 4', 0) or 0
        cols = []
        for c in HEADERS["students"]:
            q = sqlq_col(c)
            cols.append(f'CASE WHEN {q} > 4 THEN NULL ELSE {q} END AS {q}'
                        if c == "prior_gpa" else q)
        ctx.conn.execute(
            f'CREATE OR REPLACE VIEW "s4_students" AS '
            f'SELECT {", ".join(cols)} FROM "{src}"')
        ctx.views["students"] = "s4_students"
        ctx.log("S4", "prior_gpa > 4 nulled (flagged for imputing)", int(n),
                "GPA ceiling is 4.0; anything above is impossible")
    # wellbeing: stress/mood outside 1..5 → NULL
    if "wellbeing" not in ctx.missing:
        src = ctx.view("wellbeing")
        ns = ctx.q1(f'SELECT count(*) FROM "{src}" WHERE "stress_level" IS NOT NULL '
                    f'AND ("stress_level" < 1 OR "stress_level" > 5)', 0) or 0
        nm = ctx.q1(f'SELECT count(*) FROM "{src}" WHERE "mood" IS NOT NULL '
                    f'AND ("mood" < 1 OR "mood" > 5)', 0) or 0
        cols = []
        for c in HEADERS["wellbeing"]:
            q = sqlq_col(c)
            if c == "stress_level":
                cols.append(f'CASE WHEN {q} BETWEEN 1 AND 5 THEN {q} ELSE NULL END AS {q}')
            elif c == "mood":
                cols.append(f'CASE WHEN {q} BETWEEN 1 AND 5 THEN {q} ELSE NULL END AS {q}')
            else:
                cols.append(q)
        ctx.conn.execute(f'CREATE OR REPLACE VIEW "s4_wellbeing" AS '
                         f'SELECT {", ".join(cols)} FROM "{src}"')
        ctx.views["wellbeing"] = "s4_wellbeing"
        ctx.log("S4", "stress_level outside 1..5 nulled", int(ns),
                "validated Likert range; values 0/7 are impossible")
        ctx.log("S4", "mood outside 1..5 nulled", int(nm), "same validating logic")
    # submissions: score>100 or <0 → NULL; zero STAYS (possible real value)
    if "submissions" not in ctx.missing:
        src = ctx.view("submissions")
        n_hi = ctx.q1(f'SELECT count(*) FROM "{src}" WHERE "score" > 100', 0) or 0
        n_lo = ctx.q1(f'SELECT count(*) FROM "{src}" WHERE "score" < 0', 0) or 0
        n_zero = ctx.q1(f'SELECT count(*) FROM "{src}" WHERE "score" = 0', 0) or 0
        cols = []
        for c in HEADERS["submissions"]:
            q = sqlq_col(c)
            if c == "score":
                cols.append(f'CASE WHEN {q} > 100 THEN NULL '
                            f'WHEN {q} < 0 THEN NULL ELSE {q} END AS {q}')
            else:
                cols.append(q)
        ctx.conn.execute(f'CREATE OR REPLACE VIEW "s4_submissions" AS '
                         f'SELECT {", ".join(cols)} FROM "{src}"')
        ctx.views["submissions"] = "s4_submissions"
        ctx.log("S4", "score > 100 nulled (impossible, kept 0-stayers as REAL)",
                int(n_hi), "999 is a defect marker not a grade; 0 is a real tail "
                "value and is retained for the MNAR story")
        ctx.log("S4", "score < 0 nulled", int(n_lo), "negative grade impossible")
        ctx.log("S4", "score = 0 KEPT (possible-but-tail, not a defect)", int(n_zero),
                "decided by context: unlimited failure is possible, 999 is not")
    return ctx
