"""eda.charts_p3 — Phase 3 section figures (U / T / S), 300 DPI."""

from .charts import GREEN, GREY, ORANGE, PURPLE, RED, BLUE


def render_phase3(S, save, _style):
    B = S.get("B", {})
    U, T, Se = S.get("U", {}), S.get("T", {}), S.get("S", {})
    C = S.get("C", {})
    import matplotlib.pyplot as plt


    # ---- U1 prior GPA histogram + IMD frequency ---------------------------------
    if U.get("U1"):
        bins = U["U1"]["prior_gpa_bins"]
        if bins:
            fig, ax = plt.subplots(figsize=(7, 4))
            centers = ["%.1f-%.1f" % (b["bin_lo"], b["bin_hi"]) for b in bins]
            ax.bar(centers, [b["count"] for b in bins], color=BLUE)
            ax.tick_params(axis="x", rotation=45)
            d = U["U1"]["prior_gpa"]
            ax.text(0.98, 0.95, "median %s | IQR %s | skew %s (%s)"
                    % (d["median"], d["iqr"], d["skew"], d["skew_note"]),
                    transform=ax.transAxes, ha="right", va="top", fontsize=8,
                    color=GREY)
            _style(ax, "Incoming prior GPA", "prior GPA",
                   "students", d["n"])
            save(fig, "U1_prior_gpa_hist.png")
        imd = U["U1"]["imd_band"]["frequencies"]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar([str(x["level"]) for x in imd], [x["pct"] for x in imd],
               color=PURPLE)
        d = U["U1"]["imd_band"]
        _style(ax, "IMD band share (1 = most deprived) — ordinal: median %s, "
               "mode %s" % (d["median"], d["mode"]), "IMD band",
               "% of students", d["n"])
        save(fig, "U1_imd_band_freq.png")

    # ---- U4 MNAR missingness -------------------------------------------------------
    if U.get("U4"):
        rows = U["U4"]["missing_pct_by_term"]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar([x["group"] for x in rows], [x["missing_pct"] or 0 for x in rows],
               color=RED)
        _style(ax, "MNAR: share of submission scores missing, by term",
               "term", "missing %", U["U4"]["missing_rows_total"])
        save(fig, "U4_missing_rate_by_term.png")
        rows = U["U4"]["missing_pct_by_assessment_type"]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar([x["group"] for x in rows], [x["missing_pct"] or 0 for x in rows],
               color=ORANGE)
        _style(ax, "MNAR: missing scores by assessment type", "item type",
               "missing %", U["U4"]["missing_rows_total"])
        save(fig, "U4_missing_rate_by_type.png")
        inf = U["U4"].get("mnar_inflation")
        if inf and inf.get("inflation_points") is not None:
            fig, ax = plt.subplots(figsize=(5.6, 4))
            ax.bar(["observed\n(cleaned)", "truth\n(full data)"],
                   [inf["observed_mean"], inf["truth_mean"]],
                   color=[RED, GREEN])
            ax.set_ylim(0, 100)
            _style(ax, "What MNAR does to the average score", "",
                   "mean score",
                   "%d missing vs %d observed" % (U["U4"]["missing_rows_total"],
                                                  inf["observed_n_scores"]))
            ax.text(0.5, 0.9, "+%s points" % inf["inflation_points"],
                    transform=ax.transAxes, ha="center", fontsize=11,
                    color=RED, fontweight="bold")
            save(fig, "U4_mnar_inflation.png")
        sig = inf.get("missing_pct_by_truth_score_band")
        if sig:
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.bar([x["truth_score_band"] for x in sig],
                   [x["missing_pct"] or 0 for x in sig], color=RED)
            _style(ax, "The MNAR staircase: missing % by the TRUE score band",
                   "true score (pristine layer)", "missing %",
                   inf["truth_n_scores"])
            save(fig, "U4_mnar_staircase.png")

    # ---- U8 current standing ----------------------------------------------------------
    if U.get("U8") and U["U8"].get("standing_bins"):
        bins = U["U8"]["standing_bins"]
        fig, ax = plt.subplots(figsize=(7, 4))
        centers = ["%.0f-%.0f" % (b["bin_lo"], b["bin_hi"]) for b in bins]
        ax.bar(centers, [b["count"] for b in bins], color=BLUE)
        ax.axvline(3.85, color=RED, ls="--", lw=1)
        ax.text(3.9, max(b["count"] for b in bins) * 0.9,
                "pass line 40 (bin edge)", fontsize=8, color=RED)
        ax.tick_params(axis="x", rotation=45)
        _style(ax, "Current standing, live term 2026A (frozen week 8)",
               "standing (0-100)", "enrollments", U["U8"]["n_with_any_grade"])
        save(fig, "U8_current_standing_hist.png")

    # ---- T1 attendance decay ---------------------------------------------------------------
    if T.get("T1"):
        rows = T["T1"]["by_week"]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot([x["week"] for x in rows], [x["rate_pct"] for x in rows],
                "o-", color=BLUE)
        ax.set_xticks(range(1, 13))
        _style(ax, "Attendance decays across the term", "lecture week",
               "present+late %",
               sum(x["n_rows"] for x in rows))
        save(fig, "T1_attendance_decay.png")

    # ---- T2 clicks trajectory ------------------------------------------------------------------
    if T.get("T2"):
        rows = T["T2"]["campus_by_week"]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot([x["week"] for x in rows], [x["mean_clicks"] for x in rows],
                "o-", color=BLUE, label="campus mean daily clicks")
        spikes = T["T2"].get("top_offering_week_ratios") or []
        if spikes:
            top = spikes[0]
            dip = next((x for x in rows if x["week"] == 7), None)
            if dip:
                ax.annotate("reading week 7: campus dips\n(flagged anomaly "
                            "%s runs %.1fx high here)"
                            % (top["module"], top["ratio_vs_own_weeks"]),
                            xy=(7, dip["mean_clicks"]), xytext=(5.1, 6.8),
                            fontsize=8, color=RED,
                            arrowprops=dict(arrowstyle="->", color=RED,
                                            lw=0.9))
        ax.axvspan(6.5, 7.5, color=GREY, alpha=0.12)
        ax.set_xticks(range(1, 13))
        _style(ax, "Engagement across the term (completed terms)", "week",
               "mean clicks / student-day")
        ax.legend(fontsize=8, frameon=False)
        save(fig, "T2_clicks_weekly.png")

    # ---- T3 lateness -------------------------------------------------------------------------------
    if T.get("T3"):
        rows = T["T3"]["by_assessment_type"]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar([x["assessment_type"] for x in rows],
               [x["late_pct"] or 0 for x in rows], color=ORANGE)
        _style(ax, "Lateness by item type (due-week boundary + 2 grace days)",
               "item type", "late %", T["T3"]["overall_late_pct"])
        save(fig, "T3_late_by_type.png")

    # ---- S1 departments ------------------------------------------------------------------------------
    if Se.get("S1"):
        rows = Se["S1"]["per_department"]
        rows = sorted(rows, key=lambda x: x["pass_any_pct"])
        fig, ax = plt.subplots(figsize=(7, 4.6))
        ax.barh([x["department"] for x in rows],
                [x["pass_any_pct"] for x in rows], color=BLUE)
        ax.grid(axis="x", alpha=0.25, linewidth=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)
        ax.set_title("Pass-any rate by department (sorted)", fontsize=10,
                     loc="left")
        ax.set_xlabel("pass-any %", fontsize=9)
        save(fig, "S1_pass_by_department.png")

    # ---- S3 credit weights ----------------------------------------------------------------------------
    if Se.get("S3"):
        rows = Se["S3"]["per_credit"]
        fig, ax = plt.subplots(figsize=(6.4, 4))
        xs = [str(x["credit_points"]) for x in rows]
        ax.bar(xs, [x["pass_any_pct"] or 0 for x in rows], color=GREEN)
        _style(ax, "Pass rate by module credit weight", "credit points",
               "pass-any %", sum(x["n"] for x in rows))
        save(fig, "S3_pass_by_credit.png")

    # ---- T4 drop-week histogram --------------------------------------------------------------------------
    if T.get("T4"):
        rows = T["T4"]["by_week"]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar([x["week"] for x in rows], [x["withdrawn"] for x in rows],
               color=PURPLE)
        ax.set_xticks(range(1, 13))
        pk = T["T4"].get("peak_week")
        if pk:
            ax.annotate("peak: week %d" % pk,
                        xy=(pk, max(x["withdrawn"] for x in rows)),
                        xytext=(pk + 0.8, max(x["withdrawn"] for x in rows)),
                        fontsize=8, color=PURPLE)
        _style(ax, "When do students quit? Withdrawals by term week",
               "term week", "withdrawn", T["T4"]["total_withdrawn"])
        save(fig, "T4_drop_week.png")

    # ---- T5 weekday rhythms (two panels) -------------------------------------------------------------------
    if T.get("T5"):
        a = T["T5"]["attendance_by_weekday"]
        c = T["T5"]["clicks_by_weekday"]
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.8))
        if a:
            ax1.bar([x["weekday"] for x in a], [x["rate_pct"] or 0 for x in a],
                    color=BLUE)
            _style(ax1, "Attendance by weekday", "", "present+late %",
                   sum(x["n_sessions"] for x in a))
        if c:
            ax2.bar([x["weekday"] for x in c], [x["mean_clicks"] or 0 for x in c],
                    color=GREEN)
            _style(ax2, "Platform clicks by weekday", "", "mean clicks / student-day",
                   sum(x["n_days"] for x in c))
        fig.tight_layout()
        save(fig, "T5_weekday_rhythms.png")

    # ---- U9 engagement texture: streaks (degenerate, shown honestly) + active-day share
    if U.get("U9"):
        d = U["U9"]
        bins = d["longest_streak_hist"]
        share = d.get("active_day_share_bins")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.8))
        if bins:
            ax1.bar([x["band"] for x in bins], [x["count"] for x in bins], color=BLUE)
            _style(ax1, "Longest streak per student (degenerate here)", "consecutive active days",
                   "students", d["n_students"])
        if share:
            centers = [str(int(x["bin_lo"])) + "-" + str(int(x["bin_hi"])) for x in share]
            ax2.bar(centers, [x["count"] for x in share], color=GREEN)
            ds = d["active_day_share"]
            _style(ax2, "Share of logged days that were active", "active-day %",
                   "students", d["n_students"])
            ax2.text(0.98, 0.95, "median %s%% | min %s%%" % (ds["median"], ds["min"]),
                     transform=ax2.transAxes, ha="right", va="top", fontsize=8, color=GREY)
        fig.tight_layout()
        save(fig, "U9_streaks.png")

    # ---- E4 deadline overload (two panels) ---------------------------------------------------------------------
    if S.get("E", {}).get("E4"):
        E4 = S["E"]["E4"]
        sl = E4["sleep_by_deadline_count"]
        sc = E4["score_by_deadline_count"]
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.8))
        if sl:
            ax1.bar([x["deadline_count"] for x in sl],
                    [x["mean_sleep"] or 0 for x in sl],
                    color=[GREEN, ORANGE, RED][:len(sl)])
            _style(ax1, "Sleep by deadline count", "big deadlines that week",
                   "mean sleep (h)")
        if sc:
            ax2.bar([x["deadline_count"] for x in sc],
                    [x["mean_score"] or 0 for x in sc],
                    color=[GREEN, ORANGE, RED][:len(sc)])
            _style(ax2, "Graded scores by deadline count", "big deadlines that week",
                   "mean score (%)")
        fig.tight_layout()
        save(fig, "E4_deadline_overload.png")

    # ---- C5 calibration ------------------------------------------------------------------------------------------
    if C.get("C5", {}).get("calibration") and C["C5"]["calibration"].get("bins"):
        bins = C["C5"]["calibration"]["bins"]
        fig, ax = plt.subplots(figsize=(6.4, 4.6))
        xs = [x["predicted"] for x in bins]
        ys = [x["observed"] for x in bins]
        lim = max(100, max(xs + ys) * 1.05)
        ax.plot([0, lim], [0, lim], "--", color=GREY, lw=1,
                label="perfect calibration")
        sizes = [max(24, 900 * x["n"] / sum(b["n"] for b in bins)) for x in bins]
        ax.scatter(xs, ys, s=sizes, color=BLUE, alpha=0.85, label="decile bins")
        ax.set_xlim(0, lim)
        ax.set_ylim(0, lim)
        _style(ax, "Calibration: does a predicted mark come in as predicted?",
               "predicted mean mark (decile)", "observed mean mark",
               sum(x["n"] for x in bins))
        ax.legend(fontsize=8, frameon=False, loc="upper left")
        save(fig, "C5_calibration.png")

    # ---- C5 fairness ---------------------------------------------------------------------------------------------
    if C.get("C5", {}).get("fairness"):
        rows = C["C5"]["fairness"]["per_band_group"]
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.8))
        ax1.bar([x["band_group"] for x in rows], [x["mae"] for x in rows], color=BLUE)
        _style(ax1, "Model error by IMD group", "IMD band group", "MAE (marks)")
        ax2.bar([x["band_group"] for x in rows],
                [x["coverage"] * 100 for x in rows], color=GREEN)
        ax2.set_ylim(0, 105)
        _style(ax2, "Band coverage by IMD group", "IMD band group", "coverage %")
        fig.tight_layout()
        save(fig, "C5_fairness.png")

    return "PNG charts written (phase 3 sections)"
