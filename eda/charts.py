"""eda.charts — optional matplotlib PNG rendering of the summary.

Phase 3 styling: 300 DPI, axis units, sample sizes in titles, light grid.
Every figure is drawn ONLY from the computed summary dict — the charts can
never disagree with the numbers.
"""

import os

from .constants import TRAIN_TERMS, VAL_TERM

try:
    import matplotlib
    matplotlib.use("Agg")  # headless-safe
    import matplotlib.pyplot as plt
    HAS_MPL = True
except Exception:  # noqa: BLE001 — graceful: PNGs simply never happen
    HAS_MPL = False

DPI = 300
# Okabe-Ito derived palette: colorblind-safe, consistent across every figure
BLUE, GREEN, RED, PURPLE, ORANGE, GREY = ("#0072B2", "#009E73", "#D55E00",
                                          "#CC79A7", "#E69F00", "#7F7F7F")
LIGHT = "#bbd5ea"  # light tint of BLUE for box fills


def _style(ax, title, xlabel=None, ylabel=None, n_note=None):
    ax.set_title(title + (("  (n=%s)" % n_note) if n_note else ""),
                 fontsize=10, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9)
    ax.grid(axis="y", alpha=0.25, linewidth=0.6)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)


def make_charts(S, charts_dir):
    if not HAS_MPL:
        return "skipped: matplotlib is not installed (JSON summary unaffected)"
    os.makedirs(charts_dir, exist_ok=True)
    B, C, D, E = S["B"], S["C"], S["D"], S["E"]
    U, T, Se, G = S.get("U", {}), S.get("T", {}), S.get("S", {}), S.get("G", {})

    def save(fig, name):
        fig.savefig(os.path.join(charts_dir, name), dpi=DPI)
        plt.close(fig)

    # ---- B1 stacked outcome mix per term --------------------------------------
    terms = [x["term"] for x in B["B1"]["per_term"]]
    keys = ["pass_pct", "distinction_pct", "fail_pct", "withdrawn_pct"]
    labels = ["Pass", "Distinction", "Fail", "Withdrawn"]
    colors = [BLUE, GREEN, RED, PURPLE]
    bottoms = [0.0] * len(terms)
    fig, ax = plt.subplots(figsize=(7, 4))
    for k, lab, col in zip(keys, labels, colors):
        vals = [x[k] or 0 for x in B["B1"]["per_term"]]
        ax.bar(terms, vals, bottom=bottoms, label=lab, color=col)
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.legend(ncol=4, fontsize=8, frameon=False)
    _style(ax, "Outcome mix per term", "term",
           "% of completed enrollments",
           B["B1"]["overall"]["n"])
    save(fig, "B1_outcome_mix_by_term.png")

    # ---- B2 histogram -----------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar([x["bucket"] for x in B["B2"]["bins"]],
           [x["count"] for x in B["B2"]["bins"]], color=BLUE)
    _style(ax, "Submission scores (completed terms)", "score bucket (0-100)",
           "submissions", B["B2"]["n_scores"])
    ax.text(0.98, 0.95, "mean %s  |  sd %s  |  median-fill note: MNAR holes "
            "kept null" % (B["B2"]["mean_score"], B["B2"]["sd_score"]),
            transform=ax.transAxes, ha="right", va="top", fontsize=8,
            color=GREY)
    save(fig, "B2_score_histogram.png")

    # ---- B3 league ---------------------------------------------------------------
    mods = [x["module"] for x in B["B3"]["hardest_5"]] + \
           [x["module"] for x in B["B3"]["easiest_5"]]
    vals = [x["difficulty"] for x in B["B3"]["hardest_5"]] + \
           [x["difficulty"] for x in B["B3"]["easiest_5"]]
    bg = [RED] * 5 + [GREEN] * 5
    ps = sorted(range(len(mods)), key=lambda i: vals[i])
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh([mods[i] for i in ps], [vals[i] for i in ps],
            color=[bg[i] for i in ps])
    ax.grid(axis="x", alpha=0.25, linewidth=0.6)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Module difficulty league — hardest 5 (red) vs easiest 5 "
                 "(green)", fontsize=10, loc="left")
    ax.set_xlabel("mean engineered mark (lower = harder)", fontsize=9)
    ax.tick_params(labelsize=8)
    save(fig, "B3_module_difficulty_league.png")

    # ---- B4 attendance per term ----------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4))
    tt = [x["term"] for x in B["B4"]["per_term"]]
    ax.bar(tt, [x["rate"] or 0 for x in B["B4"]["per_term"]], color=BLUE)
    if B["B4"]["overall_rate"] is not None:
        ax.axhline(B["B4"]["overall_rate"], ls="--", c=GREY,
                   label="overall %.1f%%" % B["B4"]["overall_rate"])
        ax.legend(fontsize=8, frameon=False)
    _style(ax, "Attendance rate per term", "term", "% present+late",
           B["B4"]["n_attendance_rows"])
    save(fig, "B4_attendance_by_term.png")

    # ---- B5 deadline pressure --------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4))
    ws = [x["week"] for x in B["B5"]["by_week"]]
    cs = [x["submissions"] for x in B["B5"]["by_week"]]
    ax.bar(ws, cs, color=BLUE)
    ax.axvspan(6.5, 7.5, color=GREY, alpha=0.15)
    ax.text(7, max(cs) * 0.95, "reading week\n(week 7)", ha="center",
            fontsize=8, color=GREY)
    _style(ax, "Submissions by due week", "due week", "submissions")
    save(fig, "B5_deadline_pressure.png")

    # ---- C1 / C2 heatmaps ---------------------------------------------------------------
    def heatmap(cells, xkey, ykey, title, name):
        g = {(c[xkey], c[ykey]): c["pass_any_rate"] for c in cells}
        grid = [[g.get((x, y)) for x in (1, 2, 3)] for y in (1, 2, 3)]
        fig, ax = plt.subplots(figsize=(6.4, 4.6))
        im = ax.imshow(grid, cmap="RdYlGn", vmin=0, vmax=100)
        ax.set_xticks(range(3), ["T1", "T2", "T3"])
        ax.set_yticks(range(3), ["T1", "T2", "T3"])
        for i in range(3):
            for j in range(3):
                ax.text(j, i, str(grid[i][j]), ha="center", va="center",
                        fontsize=9)
        ax.set_title(title, fontsize=10, loc="left")
        ax.set_xlabel(xkey.replace("_", " ") + " (tercile)", fontsize=9)
        ax.set_ylabel(ykey.replace("_", " ") + " (tercile)", fontsize=9)
        fig.colorbar(im, label="pass-any %")
        save(fig, name)

    heatmap(C["C1"]["cells"], "att_tercile", "clicks_tercile",
            "Pass rate: attendance x clicks terciles",
            "C1_attendance_clicks_heatmap.png")
    heatmap(C["C2"]["cells"], "gpa_tercile", "clicks_tercile",
            "Pass rate: prior GPA x clicks terciles",
            "C2_gpa_clicks_heatmap.png")

    # ---- C3 flagged vs not ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(5.6, 4))
    ax.bar(["flagged", "not flagged"],
           [C["C3"]["pass_any_rate_flagged"] or 0,
            C["C3"]["pass_any_rate_unflagged"] or 0],
           color=[RED, GREEN])
    _style(ax, "Pass rate by score-drop flag", "", "pass-any %",
           C["C3"]["n_completed_eligible"])
    save(fig, "C3_score_drop_outcome_gap.png")

    # ---- C5 backtest --------------------------------------------------------------------------
    pw = C["C5"]["per_week"]
    if pw:
        fig, ax = plt.subplots(figsize=(7, 4))
        ws = [x["week"] for x in pw]
        ax.plot(ws, [x["mae"] for x in pw], "o-", color=BLUE,
                label="MAE (validation term)")
        ax.plot(ws, [x["band_halfwidth"] for x in pw], "s--", color=ORANGE,
                label="band +/-1.96 sd")
        ax2 = ax.twinx()
        ax2.plot(ws, [x["coverage"] for x in pw], "^:", color=GREEN,
                 label="coverage")
        ax2.set_ylim(0, 1.05)
        ax2.set_ylabel("coverage (right)", fontsize=9)
        ax2.spines[["top"]].set_visible(False)
        ax.set_xlabel("week as-of", fontsize=9)
        ax.set_ylabel("marks", fontsize=9)
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, fontsize=8, frameon=False, loc="center left")
        ax.grid(axis="y", alpha=0.25, linewidth=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)
        ax.set_title("Week-by-week prediction backtest (train %s, val %s)"
                     % (",".join(TRAIN_TERMS), VAL_TERM), fontsize=10,
                     loc="left")
        save(fig, "C5_backtest_bands.png")

    # ---- D1 / D3 IMD bars ------------------------------------------------------------------------
    bs = [x["band"] for x in D["D1"]["per_band"]]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(bs, [x["pass_any_pct"] or 0 for x in D["D1"]["per_band"]],
           color=BLUE)
    _style(ax, "Pass rate by IMD band (1 = most deprived)", "IMD band",
           "pass-any %", D["D2"]["n_bands_1_3"] + D["D2"]["n_bands_8_10"])
    ax.text(0.02, 0.95, "pooled gap (8-10 vs 1-3): %s pp"
            % D["D2"]["gap_pp"], transform=ax.transAxes, fontsize=8,
            color=RED, va="top")
    save(fig, "D1_pass_rate_by_imd.png")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(bs, [x["withdrawn_pct"] or 0 for x in D["D3"]["per_band"]],
           color=PURPLE)
    _style(ax, "Withdrawal rate by IMD band", "IMD band",
           "withdrawn %", D["D2"]["n_bands_1_3"] + D["D2"]["n_bands_8_10"])
    save(fig, "D3_withdrawal_by_imd.png")

    # ---- D4 scatter + fit ---------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    xs = [p["mean_score"] for p in D["D4"]["points"]]
    ys = [p["withdrawn_pct"] or 0 for p in D["D4"]["points"]]
    fit = D["D4"]["fit_withdrawn_on_difficulty"]
    ax.scatter(xs, ys, s=28, color=BLUE, alpha=0.8)
    if fit["slope"] is not None:
        x0, x1 = min(xs), max(xs)
        ax.plot([x0, x1], [fit["intercept"] + fit["slope"] * x0,
                           fit["intercept"] + fit["slope"] * x1], "--",
                color=RED, label="r = %.2f (n=%d modules)"
                % (fit["pearson_r"] or 0, fit["n_modules"]))
        ax.legend(fontsize=8, frameon=False)
    _style(ax, "Module difficulty vs withdrawal", "mean graded score",
           "withdrawn %")
    save(fig, "D4_difficulty_vs_withdrawal.png")

    # ---- E1 sleep timeline ------------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4))
    es = E["E1"]["series"]
    ax.plot([x["week"] for x in es], [x["mean_sleep"] for x in es], "o-",
            color=BLUE)
    for wk in (5, 6, 11, 12):
        pt = next((x for x in es if x["week"] == wk), None)
        if pt:
            ax.annotate("wk%d" % wk, (wk, pt["mean_sleep"]), fontsize=7)
    ax.axvspan(5.5, 6.5, color=RED, alpha=0.08)
    ax.axvspan(10.5, 11.5, color=RED, alpha=0.08)
    _style(ax, "Cohort weekly mean sleep (deadline weeks shaded)", "term week",
           "sleep (h)", sum(x["n_rows"] for x in es))
    save(fig, "E1_sleep_timeline.png")

    # ---- E2 corrected vs uncorrected ----------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(5.6, 4))
    ax.bar(["uncorrected", "corrected"],
           [E["E2"]["corr_uncorrected"] or 0, E["E2"]["corr_corrected"] or 0],
           color=[RED, GREEN])
    _style(ax, "Sleep-mark correlation with/without the device-A fix", "",
           "pearson r", E["E2"]["n_pairs"])
    save(fig, "E2_corr_before_after.png")

    # ---- E3 medians ------------------------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4))
    es3 = E["E3"]["weekly_medians"]
    ax.plot([x["week"] for x in es3], [x["median_stress"] for x in es3],
            "o-", color=RED, label="median stress (1-5)")
    ax.plot([x["week"] for x in es3], [x["median_mood"] for x in es3],
            "s-", color=GREEN, label="median mood (1-5)")
    ax.set_xticks(range(1, 13))
    ax.legend(fontsize=8, frameon=False)
    _style(ax, "Weekly medians — ordinal scales stay ordinal", "term week",
           "median level", es3[-1]["n_rows"] if es3 else None)
    save(fig, "E3_stress_mood_medians.png")
    from .charts_p3 import render_phase3
    render_phase3(S, save, _style)
    return "PNG charts written to %s" % charts_dir

