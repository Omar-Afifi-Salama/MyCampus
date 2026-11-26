"""eda.__main__ — CLI + orchestration.

Phase 2 contract: sections B-E (VALUES) -> data/eda_summary.json.
Phase 3 extension: sections U (univariate + MNAR), T (temporal),
S (segments), G (hypothesis tests) plus CSV table export and 300-DPI
figures.  Everything deterministic; no NaN in the JSON.
"""

import argparse
import json
import os
import time

from .db import build_db, cur_term_id
from .section_b import section_B
from .context import build_ctx
from .section_c import section_C1_C4
from .backtest import section_C5
from .section_d import section_D
from .section_e import section_E
from .univariate import section_U
from .temporal import section_T
from .segments import section_S
from .section_g import section_G
from .section_v import section_V
from .charts import make_charts, HAS_MPL
from .export import export_tables


def main(argv=None):
    t0 = time.time()
    ap = argparse.ArgumentParser(description="EDA — sections B-E (VALUES) + "
                                             "Phase 3 U/T/S/G")
    ap.add_argument("--in", dest="in_dir", default="data/clean",
                    help="input CSV dir (data/clean = pristine, "
                         "data/cleaned = repaired)")
    ap.add_argument("--out", default="data/eda_summary.json",
                    help="output JSON path")
    ap.add_argument("--charts", default="charts", help="charts output dir")
    ap.add_argument("--no-charts", action="store_true",
                    help="skip PNG rendering even if matplotlib exists")
    ap.add_argument("--tables", default=None,
                    help="Phase 3: export every tabular result as CSV here")
    ap.add_argument("--selftest", action="store_true",
                    help="run the p-value machinery reference checks")
    args = ap.parse_args(argv)

    from .tests import selftest
    if args.selftest:
        ok, msg = selftest()
        print("tests selftest: %s (%s)" % ("OK" if ok else "FAIL", msg))
        if not ok:
            raise SystemExit(1)

    indir = args.in_dir.rstrip("/")
    db, v, hdr_notes = build_db(indir)
    cur_term = cur_term_id(db)
    cur_week = 8
    ctxj = None
    for cand in (os.path.join(os.path.dirname(indir) or ".", "context.json"),
                 "data/context.json"):
        if os.path.exists(cand):
            ctxj = json.load(open(cand))
            cur_week = int(ctxj.get("current_week", 8))
            break
    # MNAR truth layer: when the input is the repaired data, the pristine
    # sibling holds the full-data scores for the inflation comparison.
    truth_dir = None
    if os.path.basename(indir) == "cleaned":
        cand = os.path.join(os.path.dirname(indir), "clean")
        if os.path.exists(os.path.join(cand, "submissions.csv")):
            truth_dir = cand

    B = section_B(db, v)
    ctx = build_ctx(db)
    C14, _completed, _current = section_C1_C4(ctx)
    C5 = section_C5(ctx, cur_week)
    C = {**C14, "C5": C5}
    D = section_D(db)
    E = section_E(db, v)
    U = section_U(db, v, truth_dir=truth_dir)
    T = section_T(db, v)
    S = section_S(db, v)
    G = section_G(db, v, ctx)
    Vv = section_V(db, v)

    summary = {
        "meta": {
            "source": ("VALUES.md sections B-E + Phase 3 sections U/T/S/G "
                       "(section A lives in cleaning_report.json)"),
            "phase": 3,
            "input_dir": indir,
            "truth_dir": truth_dir,
            "current_term": cur_term,
            "current_week": cur_week,
            "header_notes": hdr_notes or "frozen headers verified "
                                         "(enrollments, submissions, students)",
            "charts": ("disabled via --no-charts" if args.no_charts else
                       ("matplotlib available" if HAS_MPL
                        else "skipped: matplotlib not installed")),
            "definitions": {
                "pass_any": "Pass or Distinction",
                "engineered_mark": "sum(score * weight_pct / 100) over the 9 "
                                   "graded items",
                "completed": "final_result is non-empty",
            },
        },
        "B": B, "C": C, "D": D, "E": E,
        "U": U, "T": T, "S": S, "G": G, "V": Vv,
    }

    out_path = args.out
    if os.path.dirname(out_path):
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2, allow_nan=False)

    tables_note = export_tables(summary, args.tables)

    # ---- human-readable headline summary ------------------------------------
    B1, B2, B4, B5 = B["B1"], B["B2"], B["B4"], B["B5"]
    C1, C2, C3, C4 = C["C1"], C["C2"], C["C3"], C["C4"]
    pw = C["C5"]["per_week"]
    print("=" * 74)
    print("EDA headline numbers   [%s]   current term: %s (frozen week %d)"
          % (indir, cur_term, cur_week))
    print("=" * 74)
    print("B1 outcome mix overall: pass %s | distinction %s | fail %s | "
          "withdrawn %s %%"
          % (B1["overall"]["pass_pct"], B1["overall"]["distinction_pct"],
             B1["overall"]["fail_pct"], B1["overall"]["withdrawn_pct"]))
    print("B2 scores: mean %s (sd %s, n=%s)"
          % (B2["mean_score"], B2["sd_score"], B2["n_scores"]))
    print("B4 attendance overall: %s%%" % B4["overall_rate"])
    print("B5 deadline pressure: peak week %s (%s submissions), reading "
          "wk7 = %s"
          % (B5["peak_week"], B5["peak_week_submissions"],
             B5["reading_week_7_submissions"]))
    am = C1["attendance_marginal"]
    print("C1 pass-any %% by attendance tercile: T1 %s -> T3 %s"
          % (am[0]["pass_any_rate"], am[-1]["pass_any_rate"]))
    cm = C2["clicks_marginal"]
    print("C2 pass-any %% by clicks tercile (gpa tercile split): "
          "T1 %s -> T3 %s | clicks~gpa corr %s"
          % (cm[0]["pass_any_rate"], cm[-1]["pass_any_rate"],
             C2["clicks_gpa_corr"]))
    print("C3 score-drop: flag rate %s%% (n=%s), pass-any gap %s pp"
          % (C3["flag_rate_pct"], C3["n_completed_eligible"],
             C3["pass_any_gap_pp"]))
    print("C4 >25%% absence: %s%% of completed (live current term: %s of %s)"
          % (C4["absence_over25_pct"],
             C4["live_current_term"]["absence_over25_count"],
             C4["live_current_term"]["n_enrollments"]))
    if pw:
        w1, wx = pw[0], pw[-1]
        print("C5 backtest: wk1 MAE %s (band %s, cov %s) ... wk%d MAE %s "
              "(cov %s)"
              % (w1["mae"], w1["band_halfwidth"], w1["coverage"],
                 wx["week"], wx["mae"], wx["coverage"]))
        if C["C5"]["live"]:
            print("    live (2026A wk%d): mean predicted mark %s, mean "
                  "p(pass) %s"
                  % (C["C5"]["live"]["week"],
                     C["C5"]["live"]["mean_predicted_mark"],
                     C["C5"]["live"]["mean_p_pass"]))
    print("D2 IMD gap (bands 8-10 vs 1-3): %s pp" % D["D2"]["gap_pp"])
    print("E2 sleep~mark corr: corrected %s vs uncorrected %s (delta %s, "
          "n=%s)"
          % (E["E2"]["corr_corrected"], E["E2"]["corr_uncorrected"],
             E["E2"]["delta"], E["E2"]["n_pairs"]))
    # ---- Phase 3 headlines ---------------------------------------------------
    U4 = U["U4"]
    print("-" * 74)
    print("U4 MNAR: %s%% missing overall (n=%s)"
          % (U4["missing_pct_all"], U4["missing_rows_total"]))
    if U4.get("mnar_inflation") and \
            U4["mnar_inflation"].get("inflation_points") is not None:
        print("   inflation: observed mean %s vs truth %s = +%s points"
              % (U4["mnar_inflation"]["observed_mean"],
                 U4["mnar_inflation"]["truth_mean"],
                 U4["mnar_inflation"]["inflation_points"]))
    if U["U8"].get("standing"):
        print("U8 current standing (live): median %s, below-pass-line %s%%"
              % (U["U8"]["standing"]["median"],
                 U["U8"]["below_pass_line_pct"]))
    if T["T2"].get("top_offering_week_ratios"):
        top = T["T2"]["top_offering_week_ratios"][0]
        print("T2 anomaly: %s week %s at %sx its own-week mean"
              % (top["module"], top["week"], top["ratio_vs_own_weeks"]))
    print("T3 lateness overall: %s%%" % T["T3"]["overall_late_pct"])
    n_sig = sum(1 for k, t in G.items()
                if isinstance(t, dict) and t.get("p") is not None
                and t["p"] < 0.05 and k.startswith("G"))
    print("G tests: %d significant at 0.05 of %d"
          % (n_sig, G["_meta"]["n_tests"]))
    print("-" * 74)
    chart_note = "n/a"
    if not args.no_charts:
        chart_note = make_charts(summary, args.charts)
    print("charts: " + chart_note)
    print("tables: " + tables_note)
    for h in hdr_notes:
        print("WARNING (header check): " + h)
    print("wrote %s (%.1fs)" % (out_path, time.time() - t0))


if __name__ == "__main__":
    main()
