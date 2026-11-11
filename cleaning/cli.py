# -*- coding: utf-8 -*-
"""cleaning.cli — CSV output writing, md5 snapshotting, and the argparse
main() that orchestrates stages S0..S10.

Split out of the original single-file clean_data.py verbatim (no behavior
change); the report builder lives in cleaning.report.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os

from .common import Ctx, TABLES, TYPES, HEADERS, ORDER_BY, fmt_cell, sqlq_col
from .dedupe import stage_S5, stage_S6
from .load import stage_S0
from .missing import stage_S9
from .outliers import stage_S10
from .repair import stage_S1, stage_S2, stage_S3, stage_S4
from .report import _load_injections_log, build_report, verify_invariants
from .units import stage_S7, stage_S8
from .weights import stage_S4b, stage_S4c


# ================================================== output writing + checks
def write_outputs(ctx: Ctx):
    """Write the 12 cleaned CSVs — byte-exact frozen headers, NULL = empty
    cell, booleans lowercase true/false, deterministic PK row order."""
    os.makedirs(ctx.args.out, exist_ok=True)
    for t in TABLES:
        path = os.path.join(ctx.args.out, t + ".csv")
        cols = HEADERS[t]
        types = TYPES[t]
        from_v = ctx.view(t)
        n = 0
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(cols)  # FROZEN header, byte-exact
            sel = ", ".join(sqlq_col(c) for c in cols)
            cur = ctx.conn.execute(
                f'SELECT {sel} FROM "{from_v}" ORDER BY {ORDER_BY[t]}')
            while True:
                rows = cur.fetchmany(50000)
                if not rows:
                    break
                w.writerows([[fmt_cell(v, types.get(c, "str"))
                              for c, v in zip(cols, row)] for row in rows])
                n += len(rows)
        ctx.count_out[t] = n
        # verify written header byte-exactly
        with open(path, "r", encoding="utf-8") as f:
            first = f.readline().rstrip("\n")
        if first != ",".join(cols):
            raise SystemExit(f"FROZEN HEADER VIOLATION (write): {path}")
    ctx.log("S10", "cleaned CSVs written", sum(ctx.count_out.values()),
            "12 files, exact frozen headers, empty cell = NULL")


def md5_snap(paths):
    out = {}
    for p in paths:
        h = hashlib.md5()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        out[os.path.abspath(p)] = h.hexdigest()
    return out


def input_files(args):
    paths = [os.path.join(args.in_, t + ".csv") for t in TABLES
             if os.path.exists(os.path.join(args.in_, t + ".csv"))]
    for cand in _log_candidates(args):
        if os.path.exists(cand):
            paths.append(cand)  # protect the grading key file too
            break
    return paths


def _log_candidates(args):
    return [args.log,
            os.path.join(args.in_, "injections_log.json"),
            os.path.join(os.path.dirname(os.path.abspath(args.in_)),
                         "injections_log.json")]


# ==================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="MyCampus messy → cleaned pipeline (S0..S10).")
    ap.add_argument("--in", dest="in_", default="data/messy")
    ap.add_argument("--out", dest="out", default="data/cleaned")
    ap.add_argument("--report", dest="report", default="data/cleaning_report.json")
    ap.add_argument("--log", dest="log", default="data/injections_log.json",
                    help="path to injections_log.json (grading key; report-only)")
    ap.add_argument("--scale", dest="scale", default="full",
                    choices=["small", "full"],
                    help="Cleaning is scale-independent; the flag exists to "
                         "mirror the generator vocabulary (documented no-op).")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.in_):
        print(f"STOP: input directory '{args.in_}' does not exist yet — the "
              f"messy data (data/messy) must be generated first "
              f"(generate_data.py → make_messy.py). Nothing was done.")
        return 2

    ctx = Ctx(args)
    src_paths = [os.path.join(args.in_, t + ".csv") for t in TABLES
                 if os.path.exists(os.path.join(args.in_, t + ".csv"))]
    md5_before = md5_snap(src_paths)

    stage_S0(ctx)
    stage_S1(ctx)
    stage_S2(ctx)
    stage_S3(ctx)
    stage_S4(ctx)
    stage_S4b(ctx)
    stage_S4c(ctx)
    stage_S5(ctx)
    stage_S6(ctx)
    stage_S7(ctx)
    stage_S8(ctx)
    stage_S9(ctx)
    stage_S10(ctx)

    write_outputs(ctx)
    invariant = verify_invariants(ctx)
    md5_after = md5_snap(src_paths)

    # grading key read ONLY here, after all cleaning decisions are locked in
    log_path = next((c for c in _log_candidates(args) if os.path.exists(c)), None)
    ctx.log_items = _load_injections_log(log_path)

    report = build_report(ctx, invariant, md5_before, md5_after)
    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")

    print("\n=== SUMMARY (in → out rows) ===")
    for t in TABLES:
        c = report["counts_per_table_in_vs_out"][t]
        print(f"  {t:22s} {c['in']:>9d} → {c['out']:>9d}")
    r = report["recovery"]
    do = r.get("device_offset", {})
    print(f"\nDevice-A offset estimated: {do.get('estimated_from_data')} "
          f"(planted {do.get('planted')}, applied: {do.get('applied')})")
    mn = r.get("mnar", {})
    if mn:
        print(f"MNAR: {mn.get('statement')}")
        print(f"      bias-on-mean = {mn.get('bias_on_mean_pp')} pp")
    imp = r.get("imputation", {})
    print(f"Imputations: imd_band mode-within-region {imp.get('imd_band')}")
    print(f"             wellbeing MAE {imp.get('wellbeing_mae')}")
    wt = r.get("weights", {})
    if wt:
        print(f"Weights: {wt.get('n_offering_broken')} offerings with "
              f"Σweight≠100 in → {wt.get('n_fixed')} rescaled to Σ=100 "
              f"(items exact vs pristine: {wt.get('items_recovered_exact')}"
              f"/{wt.get('items_pristine')})")
    bd = r.get("backdated", {})
    if bd:
        print(f"Backdated: {bd.get('n_planted')} planted → "
              f"{bd.get('n_dropped')} dropped")
    print(f"\nReport → {args.report}")
    print("Invariants:", report["invariants"])
    print("\nFULL RECOVERY REPORT:")
    print(json.dumps(r, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
