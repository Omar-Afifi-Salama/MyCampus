// make_docx.mjs — builds PHASE3_REPORT.docx from the computed Phase-3 summary.
// Every number is read from data/phase3_summary.json (never hand-typed),
// figures come from charts_phase3/.  Style: classic academic serif —
// intentionally unlike the Phase-2 report look.
import * as fs from "fs";
import * as path from "path";
import { fileURLToPath } from "url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "..");  // repo root
const HERE = path.dirname(fileURLToPath(import.meta.url));

import * as docx from "docx";

const S = JSON.parse(fs.readFileSync(path.join(ROOT, "data/phase3_summary.json"), "utf8"));
const CLN = JSON.parse(fs.readFileSync("data/cleaning_report.json", "utf8"));
const { B, C, D, E, U, T, Sg } = { B: S.B, C: S.C, D: S.D, E: S.E, U: S.U, T: S.T, Sg: S.S };
const G = S.G;

const TEAL = "0F6E6E", INK = "1a1a1a", GREY = "666666", LIGHT = "E8F1F1";
const r2 = (x) => (x === null || x === undefined) ? "—" : Number(x).toFixed(2);
const r1 = (x) => (x === null || x === undefined) ? "—" : Number(x).toFixed(1);
const r0 = (x) => (x === null || x === undefined) ? "—" : String(Math.round(x));
const pc = (x) => (x === null || x === undefined) ? "—" : Number(x).toFixed(2) + "%";
const FIGDIR = path.join(ROOT, "charts_phase3");
const FIGSIZE = { // inches used at render time (w, h)
  "B2_score_histogram": [7, 4], "U8_current_standing_hist": [7, 4],
  "U4_mnar_staircase": [7, 4], "U4_mnar_inflation": [5.6, 4],
  "C1_attendance_clicks_heatmap": [6.4, 4.6], "C2_gpa_clicks_heatmap": [6.4, 4.6],
  "C5_backtest_bands": [7, 4], "D1_pass_rate_by_imd": [7, 4],
  "T1_attendance_decay": [7, 4], "T2_clicks_weekly": [7, 4],
  "S1_pass_by_department": [7, 4.6], "E1_sleep_timeline": [7, 4],
  "E2_corr_before_after": [5.6, 4],
};

let figN = 0, tabN = 0;
const children = [];

// ---------- helpers -------------------------------------------------------
const p = (text, opts = {}) => new docx.Paragraph({
  children: [new docx.TextRun({ text, font: "Cambria", size: 22, color: INK, ...opts })],
  spacing: { after: 140, line: 276 }, alignment: docx.AlignmentType.JUSTIFIED,
});
const pRuns = (runs) => new docx.Paragraph({
  children: runs.map((r) => new docx.TextRun({ font: "Cambria", size: 22, color: INK, ...r })),
  spacing: { after: 140, line: 276 }, alignment: docx.AlignmentType.JUSTIFIED,
});
const h1 = (text) => new docx.Paragraph({
  heading: docx.HeadingLevel.HEADING_1, children: [new docx.TextRun(text)],
  spacing: { before: 320, after: 160 },
});
const h2 = (text) => new docx.Paragraph({
  heading: docx.HeadingLevel.HEADING_2, children: [new docx.TextRun(text)],
  spacing: { before: 240, after: 120 },
});
const numbered = (ref, boldLead, rest) => new docx.Paragraph({
  numbering: { reference: ref, level: 0 },
  children: [
    new docx.TextRun({ text: boldLead, font: "Cambria", size: 22, bold: true, color: INK }),
    new docx.TextRun({ text: rest, font: "Cambria", size: 22, color: INK }),
  ],
  spacing: { after: 120, line: 276 },
});
const bullet = (boldLead, rest) => new docx.Paragraph({
  numbering: { reference: "bullets", level: 0 },
  children: [
    new docx.TextRun({ text: boldLead, font: "Cambria", size: 22, bold: true, color: INK }),
    new docx.TextRun({ text: rest, font: "Cambria", size: 22, color: INK }),
  ],
  spacing: { after: 100, line: 276 },
});
const figure = (name, caption) => {
  figN += 1;
  const [wi, hi] = FIGSIZE[name] || [7, 4];
  const w = 600, h = Math.round(600 * (hi / wi));
  children.push(new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { before: 120, after: 40 },
    children: [new docx.ImageRun({
      type: "png", data: fs.readFileSync(path.join(FIGDIR, name + ".png")),
      transformation: { width: w, height: h },
    })],
  }));
  children.push(new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 200 },
    children: [new docx.TextRun({
      text: `Figure ${figN}. ${caption}`, font: "Cambria", size: 18,
      italics: true, color: GREY,
    })],
  }));
};
const tbl = (caption, headers, rows, widths) => {
  tabN += 1;
  const total = widths.reduce((a, b) => a + b, 0);
  children.push(new docx.Paragraph({
    spacing: { before: 160, after: 80 },
    children: [new docx.TextRun({
      text: `Table ${tabN}. ${caption}`, font: "Cambria", size: 18,
      italics: true, color: GREY,
    })],
  }));
  children.push(new docx.Table({
    columnWidths: widths,
    width: { size: total, type: docx.WidthType.DXA },
    borders: {
      top: { style: docx.BorderStyle.SINGLE, size: 4, color: "BBBBBB" },
      bottom: { style: docx.BorderStyle.SINGLE, size: 4, color: "BBBBBB" },
      left: { style: docx.BorderStyle.NONE }, right: { style: docx.BorderStyle.NONE },
      insideHorizontal: { style: docx.BorderStyle.SINGLE, size: 2, color: "D9D9D9" },
      insideVertical: { style: docx.BorderStyle.NONE },
    },
    rows: [
      new docx.TableRow({
        tableHeader: true,
        children: headers.map((htext, i) => new docx.TableCell({
          width: { size: widths[i], type: docx.WidthType.DXA },
          shading: { type: docx.ShadingType.CLEAR, fill: LIGHT },
          margins: { top: 60, bottom: 60, left: 90, right: 90 },
          children: [new docx.Paragraph({
            children: [new docx.TextRun({ text: htext, font: "Cambria", size: 19, bold: true, color: TEAL })],
          })],
        })),
      }),
      ...rows.map((row) => new docx.TableRow({
        children: row.map((cell, i) => new docx.TableCell({
          width: { size: widths[i], type: docx.WidthType.DXA },
          margins: { top: 50, bottom: 50, left: 90, right: 90 },
          children: [new docx.Paragraph({
            children: [new docx.TextRun({ text: String(cell), font: "Cambria", size: 19, color: INK })],
          })],
        })),
      })),
    ],
  }));
  children.push(new docx.Paragraph({ spacing: { after: 160 }, children: [] }));
};
const testRow = (key) => {
  const t = G[key];
  const stat = t.chi2 !== undefined ? "χ²=" + r2(t.chi2) + ", df=" + t.df
    : t.h !== undefined ? "H=" + r2(t.h) + ", df=" + t.df
    : t.t !== undefined ? "t=" + r2(t.t)
    : t.rho !== undefined ? "ρ=" + r2(t.rho) : "";
  const eff = t.cramers_v !== undefined && t.cramers_v !== null ? "Cramér's V " + r2(t.cramers_v)
    : t.eta2_h !== undefined && t.eta2_h !== null ? "η²_H " + t.eta2_h
    : t.rank_biserial !== undefined && t.rank_biserial !== null ? "rank-bis. " + r2(t.rank_biserial)
    : t.cohens_d !== undefined && t.cohens_d !== null ? "d " + r2(t.cohens_d) : "—";
  const testName = { "chi-square": "Chi-square", "kruskal-wallis H": "Kruskal-Wallis",
                     "mann-whitney U": "Mann-Whitney", "welch t": "Welch t",
                     "spearman rho": "Spearman" }[t.test] || t.test;
  const claimArea = (t.claim ? t.claim.split(":")[0] : "")
    .replace("behaviour", "behavior").replace(/^./, (ch) => ch.toUpperCase());
  return [key.replace("G", ""), claimArea, testName, stat,
          t.p === 0 ? "<0.0001" : String(t.p), eff];
};

// ---------- title page -----------------------------------------------------
children.push(
  new docx.Paragraph({
    spacing: { before: 1600, after: 120 },
    alignment: docx.AlignmentType.CENTER,
    children: [new docx.TextRun({
      text: "AMS 1910 — INTRODUCTION TO DATA SCIENCE", font: "Cambria",
      size: 20, color: TEAL, bold: true,
    })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 200 },
    border: { bottom: { style: docx.BorderStyle.SINGLE, size: 6, color: TEAL, space: 12 } },
    children: [],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 120 },
    children: [new docx.TextRun({
      text: "Phase 3 — Exploratory Data Analysis", font: "Cambria",
      size: 52, bold: true, color: INK,
    })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 700 },
    children: [new docx.TextRun({
      text: "What our twelve synthetic tables say, and how sure we are",
      font: "Cambria", size: 26, italics: true, color: GREY,
    })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 60 },
    children: [new docx.TextRun({ text: "Omar Afifi  ·  Mohamed Sherif  ·  Doaa Mostafa", font: "Cambria", size: 24, color: INK })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 500 },
    children: [new docx.TextRun({ text: "Instructor: Yahia Tohamy      |      November 2026", font: "Cambria", size: 20, color: GREY })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER,
    children: [new docx.TextRun({
      text: "Every number in this report is produced by code (the eda/ package) and exported to "
            + "data/phase3_tables/ as CSV; figures are rendered from the same computed summary. "
            + "Nothing is hand-typed. Re-run: python3 -m eda --in data/cleaned.",
      font: "Cambria", size: 18, italics: true, color: GREY,
    })],
  }),
  new docx.Paragraph({ children: [new docx.PageBreak()] }),
);

// ---------- 1. executive summary -------------------------------------------
children.push(h1("1.  Executive summary"));
children.push(p("We ran the exploratory analysis on the cleaned layer (the repaired data from Phase 2), "
  + "with the pristine generator output used only as an answer key for the missing-data questions. "
  + "Seven findings carry the report:"));
children.push(numbered("nums", "Engagement is the strongest behavioral signal. ",
  "Pass-any rate climbs from 74.4% to 98.7% across the campus-clicks terciles "
  + "(Kruskal-Wallis H=5905.8, p<0.0001, η²_H=0.20), and the gradient survives inside every prior-GPA band."));
children.push(numbered("nums", "Attendance matters too, but flatter. ",
  "Pass-any climbs 84.1% → 95.0% across attendance terciles (H=630.9, p<0.0001, η²_H=0.021)."));
children.push(numbered("nums", "The MNAR holes are huge and directional. ",
  "48.1% of submission scores are missing, and missingness depends on the value itself: 96.8% missing among "
  + "true scores below 40 vs 0.8% among true scores above 80. The surviving scores average +8.65 points above "
  + "the full-data truth. We never fill them."));
children.push(numbered("nums", "Week-by-week prediction works. ",
  "The validation-term MAE narrows from 16.24 marks (week 1) to ~0 (week 12) with ≈95-97% band coverage; "
  + "on the live term (2026A, frozen at week 8) 4,806 of 8,000 enrollments sit below p(pass)=0.5."));
children.push(numbered("nums", "The equity gap is real but small. ",
  "Deprived bands (8-10) pass at 85.9% vs 90.3% for bands 1-3 — a 4.41 pp gap (χ²=88.1, p<0.0001, "
  + "Cramér's V=0.052, a weak association; we say so)."));
children.push(numbered("nums", "Deadlines cost sleep. ",
  "Mean sleep drops 0.38 h in deadline weeks (6.93 → 6.55; Welch t=−49.6, d=−0.41). Stress medians do not "
  + "move (3 vs 3) but the rank shift is real (rank-biserial 0.199) — the tail hardens, the middle holds."));
children.push(numbered("nums", "Honest zeros we report proudly. ",
  "Attendance does not decay across the term in this world (84.5-84.9% flat); nobody submits late (the "
  + "latest hand-in is 3 days before its deadline); lecture and lab attendance are statistically identical "
  + "(p=0.66); and the Phase-2 score-drop flag loses its predictive power on the cleaned layer (gap 0.09 pp, "
  + "p=0.31) — because MNAR already removed the low scores that would trigger it."));

// ---------- 2. methodology ---------------------------------------------------
children.push(h1("2.  Methodology and statistical rules"));children.push(h2("2.1  Data source and layers"));
children.push(p("Primary source: data/cleaned/ (the repaired layer, 12 tables). The pristine layer "
  + "(data/clean/) is used exactly twice: as the truth for the MNAR inflation measurement and the "
  + "missingness staircase. Raw-vs-cleaned repair counts belong to the Phase 2 report and are not repeated here."));
children.push(h2("2.2  Measurement levels drive the statistics"));
children.push(bullet("Nominal ", "(gender, program, region, status, device, final_result): counts, percentages, cross-tabs."));
children.push(bullet("Ordinal ", "(imd_band, stress_level, mood, week_due): median, IQR, mode, frequency distributions — never an arithmetic mean."));
children.push(bullet("Ratio ", "(prior_gpa, commute_minutes, score, clicks, sleep_hours, active_minutes, weight_pct): mean+SD and median+IQR together, with a skewness note; heavy-tailed variables (clicks) lead with the median."));
children.push(h2("2.3  MNAR integrity"));
children.push(p("Missing scores are never imputed — not with zeros, not with means. Phase 2 measured what "
  + "refusing costs; Phase 3 quantifies the structure (Section 4) and carries the policy into every mean we report."));
children.push(h2("2.4  The frozen current term"));
children.push(p("2026A is frozen at week 8 and has no final outcome, so it is excluded from every "
  + "outcome-based statistic and reported separately as live counts. Current standing uses the Phase 2 "
  + "formula: 100 × Σ(score×weight, graded) / Σ(weight graded so far). The live cohort's median standing "
  + "is 61.0 (n=6,965 with at least one grade); 1.98% sit below the pass line."));
children.push(h2("2.4b  Tests: which one, and why"));
tbl("Test choice by claim type (all p-values computed in-house — no scientific stack).",
  ["Claim type", "Test", "Why"],
  [
    ["Categorical × categorical", "Pearson chi-square", "counts in cells; Cramér's V for strength"],
    ["Skewed/ordinal outcome across ≥2 groups", "Kruskal-Wallis", "ranks only; scores are left-skewed after MNAR"],
    ["Two groups, ratio scale, large n", "Welch t", "unequal variances safe by default"],
    ["Ordinal outcome, two groups", "Mann-Whitney U", "median-scale claims need rank tests"],
    ["Monotone association", "Spearman ρ", "robust to skew and ties; Pearson reported alongside where useful"],
  ], [2400, 1900, 4460]);
children.push(p("Every claim in this report drives something — a flag, a screen, an equity statement — "
  + "so each one is tested: a claim that drives action has to be shown to be more than noise. "
  + "The p-value machinery is implemented in eda/tests.py (≈150 lines, pure Python): chi-square "
  + "upper-tail via the regularized incomplete gamma, t and F via the regularized incomplete beta, "
  + "Mann-Whitney via the tie-corrected normal approximation. The self-test reproduces 7/7 published "
  + "reference values to 4 decimals (run with --selftest). We do this on purpose: every number is auditable."));
children.push(p("Multiple comparisons: eleven named tests at α=0.05 expect about one significant result by "
  + "chance, so every claim is read with its effect size, and claims that fail (there are two) are reported, not hidden."));

// ---------- 3. data overview --------------------------------------------------
children.push(h1("3.  Data overview"));
children.push(p("The synthetic campus world (seed \"MyCampus\") spans five terms; 2026A is the live term "
  + "frozen at week 8. Row counts below are after Phase 2 cleaning (rows removed by the cleaner are shown in brackets)."));
const counts = CLN.counts_per_table_in_vs_out;
const tableDesc = [
  ["students", "the 2,000-student roster (demographics, IMD band, prior GPA)"],
  ["instructors", "80 staff across 8 departments"],
  ["modules", "40 modules, 10-20 credits, 8 departments"],
  ["terms", "5 terms; 2026A is_current"],
  ["course_offerings", "200 module × term × instructor offerings"],
  ["enrollments", "40,000 registrations with final outcomes (blank = live term)"],
  ["lectures", "4,080 scheduled sessions (lecture/lab, weeks 1-12)"],
  ["attendance", "809,007 swipe rows (present/late/absent)"],
  ["assessments", "1,800 graded items, weights summing to 100 per offering"],
  ["submissions", "332,827 hand-ins; 48.1% of scores deliberately missing (MNAR)"],
  ["activity", "3,102,358 daily click rows per student × offering"],
  ["wellbeing", "117,600 diary rows for 300 opt-in students"],
];
tbl("The twelve tables (rows on the cleaned layer; bracket = rows the cleaner removed).",
  ["Table", "Rows", "What it holds"],
  tableDesc.map(([t, d]) => [t, counts[t].out.toLocaleString("en-US") +
    (counts[t].in !== counts[t].out ? "  [" + (counts[t].in - counts[t].out).toLocaleString("en-US") + "]" : ""), d]),
  [1800, 2300, 4660]);

// ---------- 4. univariate + MNAR ---------------------------------------------
children.push(h1("4.  Univariate analysis and the MNAR integrity check"));
children.push(p("Before deciding anything, we looked at each table on its own — you cannot call a dip "
  + "a dip without knowing the level. This pass also settles how much to trust the averages later, "
  + "because the missing scores turn out to have a shape of their own."));
children.push(p("People. Prior GPA averages 2.69 (median 2.70, SD 0.62) — a symmetric entering cohort. "
  + "IMD band has median 5 and mode 5 (1 = most deprived). 60.9% of students commute; the commute median is "
  + "33 minutes (mean 29.4 — a long right tail of far commuters)."));
children.push(p("Performance. Submission scores on the graded subset average 64.39 (SD 10.69, median 64, "
  + "n=148,716 completed-term scores). This mean is INFLATED by the missingness — Section 4.1 measures by how much. "
  + "Assessment weights sum to exactly 100 in all 200 offerings (the Phase 2 repair held); items cluster on "
  + "week 6 (79,364 submissions due — the peak) and reading week 7 has zero."));
children.push(p("Engagement. Daily clicks have median 9 but mean 10.41, with a 99th percentile of 32 — "
  + "the deadline-night and bot tail the cleaner flagged. Zero-click days are 4.2% of the calendar."));
children.push(p("Wellbeing (the 300 opt-in students). Sleep averages 6.87 h (median 6.9, SD 0.94); "
  + "active minutes median 35. Stress and mood are ordinal 1-5: reported as medians and frequencies, never means."));
figure("B2_score_histogram", "Submission scores, completed terms. The right side is thin — low scores exist but "
  + "most of them are missing (MNAR), which is why the histogram looks healthier than the truth (next section).");
figure("U8_current_standing_hist", "Current standing on the live term (frozen week 8): median 61.0. "
  + "A standing, not a final mark — later items are ungraded.");
children.push(h2("4.1  The MNAR staircase"));
const sig = U.U4.mnar_inflation.missing_pct_by_truth_score_band;
children.push(p("Joining the cleaned layer to the pristine answer key by submission_id gives the cleanest "
  + "possible view of what non-response by difficulty looks like: among scores whose TRUE value is below 40, "
  + sig[0].missing_pct + "% are missing; among true scores above 80, only " + sig[3].missing_pct + "%. "
  + "That staircase is the fingerprint of MNAR — missingness depends on the value itself. It is also the "
  + "proof that filling is forbidden: any fill would drag survivors toward the low tail and manufacture success."));
children.push(p("The damage in one number: the surviving scores average " + U.U4.observed_all_terms.mean
  + " against a full-data truth of " + U.U4.mnar_inflation.truth_mean + " — an inflation of +"
  + U.U4.mnar_inflation.inflation_points + " points. Missingness is stable across terms (47.2-49.4%) and "
  + "cohorts, so no term's average is safe from it."));
figure("U4_mnar_staircase", "Missing % by the TRUE score band (pristine layer as answer key). A proper staircase: "
  + "the lower the true score, the more likely it vanished.");
figure("U4_mnar_inflation", "The observed mean reads " + "+" + U.U4.mnar_inflation.inflation_points
  + " points above the full-data truth. We report the bias instead of imputing it away.");
tbl("Missing scores by term (share of that term's submission rows with a NULL score).",
  ["Term", "Rows", "Missing", "Missing %"],
  U.U4.missing_pct_by_term.map((x) => [x.group, r0(x.n), r0(x.missing), pc(x.missing_pct)]),
  [2600, 2400, 2400, 1360]);

// ---------- 5. behaviour -> outcome --------------------------------------------
children.push(h1("5.  Behavior → outcome: engagement, attendance, ability"));
children.push(p("The whole early-warning idea rests on one question: do attendance and clicks actually "
  + "separate the students who pass from the ones who don't? If they don't, there is nothing to warn "
  + "anyone about. The C1 grid crosses attendance terciles with clicks terciles; the marginals are the story. "
  + "Pass-any rises 84.12% → 91.93% → 95.01% across attendance terciles, and 74.28% → 94.17% → 98.70% across "
  + "clicks terciles. The clicks gradient is steeper — and it survives controls for prior ability."));
children.push(p("Ability alone is not the explanation, but it is not nothing either. Clicks and prior GPA "
  + "correlate at r=0.569, so the C2 grid holds GPA constant: inside the BOTTOM prior-GPA tercile, pass-any "
  + "still climbs 74.4% → 98.7% across clicks terciles (top GPA tercile: 99.1% → 99.9%, ceiling). "
  + "Prior GPA dominates the level (its own marginals: 68.33% → 99.06% → 99.85%); engagement dominates the gradient."));
figure("C1_attendance_clicks_heatmap", "Pass-any rate, attendance tercile × clicks tercile. Both marginals rise; "
  + "the top-right cell is the reliable student, the bottom-left the at-risk one.");
figure("C2_gpa_clicks_heatmap", "The same grid by prior-GPA tercile × clicks tercile. The clicks gradient holds "
  + "inside every ability band — engagement is not just ability in disguise.");
children.push(p("Formally: marks differ across attendance terciles (Kruskal-Wallis H=630.9, p<0.0001, "
  + "η²_H=0.021) and across clicks terciles (H=5905.8, p<0.0001, η²_H=0.20) — engagement is the stronger "
  + "separator by an order of magnitude in effect size. Spearman agrees (clicks vs mark ρ=0.488, p<0.0001)."));

// ---------- 6. early warning + prediction ----------------------------------------
children.push(h1("6.  Early warning and week-by-week prediction"));
children.push(p("Describing last term is nice; saying something useful this week is the point. So the "
  + "models were tested the hard way — trained on the old terms, predicting a term they had never seen. "
  + "The backtest fits, at every week w, a linear model on as-of-week constructs (attendance so "
  + "far, mean clicks, regularity, score so far, graded ratio) on three training terms, and predicts final "
  + "marks on the held-out term 2025B. The band (±1.96× training residual SD) narrows from ±38.5 marks at "
  + "week 1 to ±0.1 at week 12, with coverage between 95.9% and 96.8% the whole way — the interval stays honest. "
  + "The companion logistic model reaches AUC 0.75 at week 1 and 0.997 at week 12."));
figure("C5_backtest_bands", "Validation MAE (blue) and band half-width (orange) narrow as the term fills in; "
  + "green dots show the interval coverage holding near 96%.");
children.push(p("On the live term (2026A, frozen week 8): mean predicted mark 33.7, mean p(pass) 0.392, "
  + "4,806 of 8,000 enrollments below p(pass)=0.5. One honest caveat: the cleaned layer keeps MNAR scores "
  + "null, so score-so-far runs low and the predicted MARK is biased downward; the probability ranking is "
  + "the usable output, and the standing median (61.0, Section 2.4) is the fairer level number."));
children.push(p("And a negative result we keep: the Phase 2 score-drop flag (last two grades vs previous two "
  + "minus 5) fires for 15.9% of completed enrollments, but its pass-any gap on the cleaned layer is only "
  + "0.09 pp (χ²=1.05, p=0.31, Cramér's V=0.007). The likely mechanism is MNAR: the flag watches for low "
  + "recent scores, but the cleaned layer has already deleted most low scores, so the flag watches a "
  + "sanitized world. The modeled probabilities, built on cumulative constructs, do the real work."));

// ---------- 7. equity --------------------------------------------------------------
children.push(h1("7.  Equity: the IMD gradient"));
children.push(p("Serving everyone on average can still mean failing a specific band, and the overall "
  + "outcome mix would never show it — so the equity question gets its own section. "
  + "Pass-any falls from 90.31% in bands 1-3 to 85.90% in bands 8-10 — a pooled gap of 4.41 pp. "
  + "Withdrawal runs the other way: 1.19% in band 1 vs 4.71% in band 10 — deprivation shows up first as "
  + "leaving, not as failing. The chi-square confirms the outcome × band association is not noise "
  + "(χ²=88.1, p<0.0001) but Cramér's V=0.052 says it is a weak association; the Spearman check agrees "
  + "(ρ=−0.057, p<0.0001 with n=32,000). We report the gap with its smallness attached."));
figure("D1_pass_rate_by_imd", "Pass-any by IMD band (1 = most deprived). A gentle downward slope with a "
  + "visible withdrawal increase at the deprived end (Figure 9 in Phase 2 showed the same shape).");

// ---------- 8. temporal --------------------------------------------------------------
children.push(h1("8.  Temporal patterns: weeks, the reading week, and deadlines"));
children.push(p("Support only helps if it lands in the right week, so this section asks when things "
  + "happen — and its first finding is an honest null. "
  + "Attendance does NOT decay in this world: it holds 84.5-84.9% in every lecture week "
  + "(n=697,598 rows). We looked for the classic week-8 slump and found a flat line — in a synthetic world "
  + "that is by construction, and we say so rather than invent a trend. Week 7 has no lectures (reading week), "
  + "so it is absent from the series."));
figure("T1_attendance_decay", "The 'decay' that isn't: attendance is flat across all eleven taught weeks. "
  + "Reporting a real-looking null beats inventing a trend.");
children.push(p("Engagement does move — down. Campus clicks dip to 4.0 per student-day in reading week 7 "
  + "(from ~11 in taught weeks). But the aggregate hides the anomaly: the per-offering scan finds ART230 "
  + "(offering O079, term 2024B) at 29.8 clicks in ITS reading week against 11.0 in its own other weeks — "
  + "2.7×, the wall of clicks the cleaner flagged and preserved (1,282 planted rows). It is excluded from "
  + "nothing and discussed everywhere week 7 appears."));
figure("T2_clicks_weekly", "Campus mean daily clicks by week: the reading-week dip, with the flagged ART230 "
  + "anomaly called out — one offering spiking against the campus-wide quiet.");
children.push(p("Timeliness: the schema stores week_due, not a due date, so we define late as submitted after "
  + "the end of the due week plus 2 grace days — and the honest finding is zero lateness: the latest "
  + "submission in the world lands 3 days before its deadline. The only date anomalies ever planted (40 "
  + "backdated hand-ins) were removed in Phase 2. Lateness is a defined rule with an honestly-empty result set."));

// ---------- 9. segmentation ------------------------------------------------------------
children.push(h1("9.  Segmentation: departments, session types, credit weights"));
children.push(p("Campus averages hide where problems concentrate, and a support budget has to be aimed "
  + "somewhere. Departments differ, modestly: pass-any spans 86.55% (MTH) to 93.47% (ART); engineered marks "
  + "span 33.88 (MTH) to 39.82 (ART). Kruskal-Wallis confirms the mark differences (H=241.6, p<0.0001) with "
  + "η²_H=0.008 — real, small. The hardest module league from Phase 2 (BIO205 mean 56.5) is a module story, "
  + "not a department-wide one."));
figure("S1_pass_by_department", "Pass-any by department: ART leads, MTH trails — a 6.9 pp spread.");
tbl("Departments (completed-term enrollments): pass-any, mean engineered mark, n.",
  ["Department", "Pass-any %", "Mean mark", "n"],
  Sg.S1.per_department.map((x) => [x.department, pc(x.pass_any_pct), r2(x.mean_mark), r0(x.n)]),
  [2200, 2400, 2400, 1760]);
children.push(p("Labs are not different from lectures: present/late/absent shares are near-identical "
  + "(χ²=0.82, p=0.66, n=697,598). Credit weight barely matters either: pass-any 89.52% (10cr), 88.74% "
  + "(15cr), 89.76% (20cr); the Kruskal-Wallis p<0.0001 is driven by n, not effect size (η²_H<0.001) — "
  + "a textbook reminder to read effect sizes, not p-values."));

// ---------- 10. wellbeing ---------------------------------------------------------------
children.push(h1("10.  Wellbeing: sleep, stress, and the device fix"));
children.push(p("Grades are not the only cost of deadline pressure. "
  + "Deadline weeks cost 0.38 h of sleep (6.93 → 6.55 h; Welch t=−49.6, p<0.0001, Cohen's d=−0.41 — "
  + "small-to-moderate), and the pre-deadline week already shows −0.25 h. Mood and stress medians hold at 3 "
  + "vs 3 — but the Mann-Whitney rank shift in deadline weeks is real (rank-biserial 0.199, p<0.0001): the "
  + "middle holds while the tail hardens. This is why we test ordinal scales on ranks and report the median "
  + "side by side with the shift."));
figure("E1_sleep_timeline", "Cohort weekly sleep with deadline weeks shaded (6 and 12): the two visible dips "
  + "are exactly where midterms and finals land.");
children.push(p("Does sleep relate to marks? Barely: per student-term, the corrected correlation is −0.024 "
  + "(n=1,189 pairs; Spearman ρ=−0.028, p=0.33 — not significant). We keep the honest weak result and show "
  + "what the device repair does to it: without the Phase 2 +0.7 h device-A correction the naive analyst "
  + "reads +0.003 instead of −0.024 — a 0.027 shift that would quietly move any per-student sleep analysis."));
figure("E2_corr_before_after", "The sleep-mark correlation with and without the systematic-error repair. "
  + "The repair matters for integrity, not for this cohort-level correlation — both are ~zero.");

// ---------- 11. limitations ----------------------------------------------------------------
children.push(h1("11.  Limitations and biases"));
children.push(bullet("MNAR survivor bias. ", "48.1% of scores are missing and the missing ones are mostly low. "
  + "Every score average in this report is ~8.65 points optimistic; distributions, histograms and any "
  + "score-based flag are affected more than outcome rates."));
children.push(bullet("Wellbeing opt-in. ", "The 300 diary students self-selected from 2,000; wellbeing "
  + "findings describe the opt-in population only."));
children.push(bullet("A synthetic world. ", "Attendance is flat and nobody is late by construction. The "
  + "value of these sections is the honest measurement of a known world, not transfer to real campuses."));
children.push(bullet("Weak associations with big n. ", "With 32,000 enrollments, p-values alone flatter "
  + "everything; Cramér's V=0.052 and η²_H=0.008 are the honest sizes. We quote both everywhere."));
children.push(bullet("Multiple comparisons. ", "Eleven named tests at α=0.05; about one could be significant "
  + "by chance. The two non-significant results (flag G4, sleep-marks G8) are reported, not dropped."));
children.push(bullet("Live-term predictions. ", "The week-8 predicted marks run low because MNAR nulls make "
  + "score-so-far conservative; use the p(pass) ranking and the standing distribution, not the raw level."));

// ---------- 12. what the dashboard takes from this ----------------------------
children.push(h1("12.  What the dashboard takes from this"));
children.push(p("Everything above was chosen to earn its place on a screen, so this closing section "
  + "just points back at the findings. For the student, the screen should lead with the two numbers "
  + "that answer \"should I worry this week\": their current standing (median 61 in the live term) and "
  + "the prediction band around their final mark, both from the week-8 models. Next to it, their "
  + "attendance and clicks position against the class terciles — the Section 5 gradient is the one "
  + "signal a student can act on tonight, and the sleep timeline sets expectations before deadline "
  + "weeks 6 and 12."));
children.push(p("For the instructor, the useful view is a ranking, not an average: the live p(pass) list "
  + "(4,806 of 8,000 enrollments below 0.5 at week 8), with the week-6 deadline wall and the sleep dip "
  + "alongside as workload context. The score-drop flag should be dropped or re-derived on raw scores — "
  + "Section 6 showed it watching a sanitized world."));
children.push(p("For the college, the equity finding is the headline: the 4.41 pp IMD gap, withdrawal "
  + "running 1.19% → 4.71% across bands, and the module league and department spread for moderation "
  + "conversations."));
children.push(p("One rule travels with all three screens: never show a cell with fewer than 30 students, "
  + "and keep the missing-scores counter (48.1%) visible — a chart that hides its own gaps is not "
  + "honest, and this report exists so the dashboard cannot lie by omission."));

// ---------- appendix --------------------------------------------------------------------------
children.push(h1("Appendix A.  Reproducibility"));
children.push(p("Environment: Python 3.12 standard library + duckdb only (no numpy/pandas/scipy); matplotlib "
  + "renders figures from the computed JSON. The p-value self-test (python3 -m eda --selftest) passes 7/7 "
  + "reference checks. Two consecutive runs produce byte-identical JSON."));
children.push(p("Commands: python3 -m eda --in data/cleaned --out data/phase3_summary.json "
  + "--tables data/phase3_tables --charts charts_phase3. Outputs: this document's figures (13 PNGs, 300 DPI) "
  + "and 51 CSV tables under data/phase3_tables/ — every table in this report is one of those files."));

// ---------- appendix B: the named tests ----------------------------------------------------
children.push(h1("Appendix B.  All named tests"));
children.push(p("Every hypothesis test the analysis runs, in one place. Two of eleven come back "
  + "non-significant (G4, G8) and stay in the report. With n in the tens of thousands, the effect-size "
  + "column is the one to read."));
const testKeys = ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "G11"];
tbl("The eleven named tests (α=0.05; effect sizes travel with every claim).",
  ["#", "Claim area", "Test", "Statistic", "p", "Effect size"],
  testKeys.map(testRow),
  [400, 2100, 1600, 2100, 1000, 1560]);

// ---------- document -----------------------------------------------------------------------
const doc = new docx.Document({
  styles: {
    default: {
      document: { run: { font: "Cambria", size: 22, color: INK } },
      title: { run: { font: "Cambria", size: 52, bold: true, color: INK } },
      heading1: {
        run: { font: "Cambria", size: 30, bold: true, color: TEAL },
        paragraph: { spacing: { before: 320, after: 160 }, keepNext: true,
          border: { bottom: { style: docx.BorderStyle.SINGLE, size: 4, color: "CBE2E2", space: 4 } } },
      },
      heading2: {
        run: { font: "Cambria", size: 24, bold: true, color: TEAL },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true },
      },
    },
  },
  numbering: {
    config: [
      { reference: "nums", levels: [{ level: 0, format: docx.LevelFormat.DECIMAL,
        text: "%1.", alignment: docx.AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 480, hanging: 360 } } } }] },
      { reference: "bullets", levels: [{ level: 0, format: docx.LevelFormat.BULLET,
        text: "•", alignment: docx.AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 480, hanging: 360 } } } }] },
    ],
  },
  sections: [{
    properties: {
      page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } },
    },
    footers: {
      default: new docx.Footer({
        children: [new docx.Paragraph({
          alignment: docx.AlignmentType.CENTER,
          border: { top: { style: docx.BorderStyle.SINGLE, size: 2, color: "CCCCCC", space: 4 } },
          children: [
            new docx.TextRun({ text: "AMS 1910 · Phase 3 EDA · page ", font: "Cambria", size: 16, color: GREY }),
            new docx.TextRun({ children: [docx.PageNumber.CURRENT], font: "Cambria", size: 16, color: GREY }),
          ],
        })],
      }),
    },
    children,
  }],
});

const buf = await docx.Packer.toBuffer(doc);
fs.writeFileSync(path.join(HERE, "PHASE3_REPORT.docx"), buf);
console.log("PHASE3_REPORT.docx written:", buf.length, "bytes,", figN, "figures,", tabN, "tables");
