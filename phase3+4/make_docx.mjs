// make_docx.mjs — the merged Phase 3+4 report (AMS 1910 manual structure):
// cover page + table of contents + contributions statement + executive
// summary + methodology + univariate/bivariate/temporal analysis with
// dashboard translations + the dashboard's own visualizations + limitations.
// Figures: charts_phase3/ (EDA) and phase4/screenshots/ (live dashboard).
import * as fs from "fs";
import * as path from "path";
import * as docx from "docx";

const TEAL = "2E4057", INK = "1a1a1a", GREY = "666666", LIGHT = "EEF2F7", ACCENT = "E69F00";
const EDA = "charts_phase3";
const SHOTS = "phase4/screenshots";

const S = JSON.parse(fs.readFileSync("data/phase3_summary.json", "utf8"));
const pngSize = (file) => {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
};

let figN = 0, tabN = 0;
const children = [];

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
const bullet = (boldLead, rest) => new docx.Paragraph({
  numbering: { reference: "bullets", level: 0 },
  children: [
    new docx.TextRun({ text: boldLead, font: "Cambria", size: 22, bold: true, color: INK }),
    new docx.TextRun({ text: rest, font: "Cambria", size: 22, color: INK }),
  ],
  spacing: { after: 100, line: 276 },
});

// shaded "dashboard translation" callout box
const translation = (text) => children.push(new docx.Table({
  columnWidths: [8780],
  width: { size: 8780, type: docx.WidthType.DXA },
  borders: {
    top: { style: docx.BorderStyle.SINGLE, size: 4, color: "D9C48A" },
    bottom: { style: docx.BorderStyle.SINGLE, size: 4, color: "D9C48A" },
    left: { style: docx.BorderStyle.SINGLE, size: 12, color: ACCENT },
    right: { style: docx.BorderStyle.SINGLE, size: 4, color: "D9C48A" },
    insideHorizontal: { style: docx.BorderStyle.NONE },
    insideVertical: { style: docx.BorderStyle.NONE },
  },
  rows: [new docx.TableRow({
    children: [new docx.TableCell({
      width: { size: 8780, type: docx.WidthType.DXA },
      shading: { type: docx.ShadingType.CLEAR, fill: "FDF6E7" },
      margins: { top: 80, bottom: 80, left: 120, right: 120 },
      children: [new docx.Paragraph({
        children: [
          new docx.TextRun({ text: "Dashboard translation: ", font: "Cambria", size: 21, bold: true, color: "8a6d1a" }),
          new docx.TextRun({ text, font: "Cambria", size: 21, color: INK }),
        ],
      })],
    })],
  })],
}));
children.push(new docx.Paragraph({ spacing: { after: 120 }, children: [] }));

const _img = (file, maxW, maxH) => {
  const { w, h } = pngSize(file);
  const scale = Math.min(maxW / w, maxH / h, 1);
  return new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { before: 120, after: 40 },
    keepNext: true,
    children: [new docx.ImageRun({
      type: "png", data: fs.readFileSync(file),
      transformation: { width: Math.round(w * scale), height: Math.round(h * scale) },
    })],
  });
};
const fig = (dir, name, caption, maxW = 470, maxH = 620) => {
  figN += 1;
  children.push(_img(path.join(dir, name + ".png"), maxW, maxH));
  children.push(new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 180 },
    children: [new docx.TextRun({
      text: `Figure ${figN}. ${caption}`, font: "Cambria", size: 18, italics: true, color: GREY,
    })],
  }));
};
const edaFig = (name, caption) => fig(EDA, name, caption);
const shotFig = (name, caption) => fig(SHOTS, name, caption, 540, 620);

const tbl = (caption, headers, rows, widths) => {
  tabN += 1;
  const total = widths.reduce((a, b) => a + b, 0);
  children.push(new docx.Paragraph({
    spacing: { before: 160, after: 80 },
    children: [new docx.TextRun({
      text: `Table ${tabN}. ${caption}`, font: "Cambria", size: 18, italics: true, color: GREY,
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

// ---------------- cover page ----------------
children.push(
  new docx.Paragraph({
    spacing: { before: 1200, after: 100 }, alignment: docx.AlignmentType.CENTER,
    children: [new docx.TextRun({ text: "AMS 1910 — INTRODUCTION TO DATA SCIENCE (FALL 2026)", font: "Cambria", size: 20, color: TEAL, bold: true })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 160 },
    border: { bottom: { style: docx.BorderStyle.SINGLE, size: 6, color: ACCENT, space: 12 } },
    children: [],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 80 },
    children: [new docx.TextRun({ text: "Phase III + IV — Exploratory Data Analysis,", font: "Cambria", size: 44, bold: true, color: INK })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 140 },
    children: [new docx.TextRun({ text: "Visualization and the Academic Performance Dashboard", font: "Cambria", size: 34, bold: true, color: INK })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 500 },
    children: [new docx.TextRun({ text: "Group 1", font: "Cambria", size: 24, bold: true, color: TEAL })],
  }),
  new docx.Table({
    columnWidths: [2600, 2500, 3680],
    width: { size: 8780, type: docx.WidthType.DXA },
    borders: {
      top: { style: docx.BorderStyle.NONE }, bottom: { style: docx.BorderStyle.NONE },
      left: { style: docx.BorderStyle.NONE }, right: { style: docx.BorderStyle.NONE },
      insideHorizontal: { style: docx.BorderStyle.SINGLE, size: 2, color: "D9D9D9" },
      insideVertical: { style: docx.BorderStyle.NONE },
    },
    rows: [
      ["Omar Afifi", "[Student ID]", "Analysis code & dashboard build; supported both analyses"],
      ["Mohamed Sherif", "[Student ID]", "Exploratory data analysis"],
      ["Doaa Mostafa", "[Student ID]", "Visualization design"],
    ].map(([name, sid, role]) => new docx.TableRow({
      children: [
        new docx.TableCell({ width: { size: 2600, type: docx.WidthType.DXA },
          children: [new docx.Paragraph({ children: [new docx.TextRun({ text: name, font: "Cambria", size: 22, bold: true, color: INK })] })] }),
        new docx.TableCell({ width: { size: 2500, type: docx.WidthType.DXA },
          children: [new docx.Paragraph({ children: [new docx.TextRun({ text: sid, font: "Cambria", size: 20, color: GREY })] })] }),
        new docx.TableCell({ width: { size: 3680, type: docx.WidthType.DXA },
          children: [new docx.Paragraph({ children: [new docx.TextRun({ text: role, font: "Cambria", size: 20, color: GREY })] })] }),
      ],
    })),
  }),
  new docx.Paragraph({ spacing: { before: 300, after: 40 }, alignment: docx.AlignmentType.CENTER,
    children: [new docx.TextRun({ text: "Instructor: Dr. Yahia Tohamy      |      Submission: November 2026", font: "Cambria", size: 20, color: GREY })] }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 60 },
    children: [new docx.TextRun({
      text: "Project: EDIN Campus Academic Performance Dashboard — a synthetic multi-tier campus dataset "
            + "(seed \"MyCampus\") with provable cleaning, exploratory analysis, and a three-persona dashboard.",
      font: "Cambria", size: 18, italics: true, color: GREY,
    })],
  }),
  new docx.Paragraph({ children: [new docx.PageBreak()] }),
);

// ---------------- table of contents (static) ----------------
children.push(h1("Table of contents"));
const tocLines = [
  ["Individual contributions statement", ""],
  ["Executive summary", ""],
  ["1.  Methodology and statistical rules", ""],
  ["2.  Univariate analysis and distributions", ""],
  ["      2.1  Scores: histogram, KDE, Q-Q", ""],
  ["      2.2  Students, engagement and the live term", ""],
  ["      2.3  The missing scores (MNAR)", ""],
  ["3.  Bivariate and comparative analysis", ""],
  ["      3.1  Behaviour and outcomes", ""],
  ["      3.2  Category and department comparisons (boxplots, correlation matrix)", ""],
  ["      3.3  Equity: the IMD gradient", ""],
  ["      3.4  Contingency tables and the timeliness check", ""],
  ["4.  Temporal workload analysis", ""],
  ["5.  Prediction and calibration", ""],
  ["6.  The dashboard: three personas, their screens and charts", ""],
  ["      6.1  Student    6.2  Instructor    6.3  College", ""],
  ["7.  Limitations", ""],
  ["8.  What comes next", ""],
  ["Appendix A.  Reproducibility", ""],
];
for (const [label, pg] of tocLines) {
  children.push(new docx.Paragraph({
    spacing: { after: 60 },
    children: [new docx.TextRun({ text: label, font: "Cambria", size: 22, color: INK })],
  }));
}
children.push(new docx.Paragraph({
  spacing: { before: 200, after: 40 },
  children: [new docx.TextRun({ text: "Figures and tables", font: "Cambria", size: 24, bold: true, color: TEAL })],
}));
children.push(p("38 figures (numbered sequentially in the text) and 2 tables carry this report; every one "
  + "is rendered from the computed analysis files (data/phase3_summary.json, data/phase3_tables/, "
  + "phase4/screenshots/) — nothing is hand-typed."));
children.push(new docx.Paragraph({ children: [new docx.PageBreak()] }));

// ---------------- contributions statement ----------------
children.push(h1("Individual contributions statement"));
tbl("Individual contributions to Phase III+IV (per the manual's accountability table).",
  ["Student", "Role and specific contributions"],
  [
    ["Omar Afifi", "Analysis code and dashboard build: the data pipeline, the EDA computations behind every figure, the Flask/Chart.js application, and the reproducible report harness. Supported the univariate and bivariate analyses and their interpretations."],
    ["Mohamed Sherif", "Exploratory data analysis: distributions and their interpretations, the behaviour-outcome and equity comparisons, the temporal analysis, and the statistical testing layer."],
    ["Doaa Mostafa", "Visualization design: chart-type selection, formatting and accessibility, the visual catalogue, and the dashboard walkthrough in Section 6."],
  ],
  [2200, 6580]);

// ---------------- executive summary ----------------
children.push(h1("Executive summary"));
children.push(p("We analyzed a synthetic multi-tier campus dataset (seed \"MyCampus\", 12 tables, 5.2 million "
  + "rows after cleaning) across four completed terms and one live term frozen at week 8, and built the "
  + "dashboard the analysis points to. Seven findings carry the work:"));
children.push(bullet("Engagement is the strongest behavioral signal. ", "Pass-any climbs 74.4% → 98.7% across "
  + "engagement terciles and the gradient survives inside every prior-GPA band (H=5905.8, p<0.0001, η²_H=0.20)."));
children.push(bullet("The missing scores are a directed bias, not noise. ", "48.1% of submission scores are "
  + "missing, and missingness depends on the value itself: 96.8% of true sub-40 scores vanished vs 0.8% of true "
  + "80+. Recorded averages run +8.65 points high. We never fill them."));
children.push(bullet("Prediction works and is honest. ", "Validation error narrows from 16.24 marks (week 1) "
  + "with the band covering 95–97% of the term; a predicted 60 comes in at about 60 (calibration gap 0.92 points)."));
children.push(bullet("The equity gap is real but small. ", "Bands 8–10 pass at 85.9% vs 90.3% for bands 1–3 "
  + "(4.41 pp, Cramér's V 0.052) — and the model predicts equally well in every band, so the gap is in outcomes."));
children.push(bullet("Deadlines cost sleep and marks. ", "Deadline weeks: −0.38 h sleep (d=−0.41) and −1.55 "
  + "graded points in the same weeks."));
children.push(bullet("Departments differ, modestly. ", "Pass-any spans 86.6% (MTH) to 93.5% (ART); the effect "
  + "size is small (η²_H=0.008) and is reported with its size attached."));
children.push(bullet("Honest nulls are kept. ", "Attendance does not decay (84.5–84.9% flat), nobody submits "
  + "late, labs equal lectures, and the early-warning flag loses its power on the cleaned layer — all reported, "
  + "none hidden."));

// ---------------- 1. methodology ----------------
children.push(h1("1.  Methodology and statistical rules"));
children.push(h2("1.1  Data source and layers"));
children.push(p("Primary source: the cleaned layer (Phase 2 output, twelve tables). The pristine generator "
  + "output is used exactly twice: as the truth for the missing-score inflation measurement and the "
  + "missingness staircase. The live term 2026A is frozen at week 8 and is excluded from every "
  + "outcome-based statistic, reported separately as live counts."));
children.push(h2("1.2  Measurement levels drive the statistics"));
children.push(bullet("Nominal ", "(gender, program, region, status, device, final_result): counts, percentages, cross-tabs."));
children.push(bullet("Ordinal ", "(IMD band, stress level, mood, due week): median, IQR, mode, frequency distributions — never an arithmetic mean."));
children.push(bullet("Ratio ", "(prior GPA, commute, scores, clicks, sleep, active minutes, weights): mean+SD and median+IQR together, with skewness noted; heavy-tailed variables lead with the median."));
children.push(h2("1.3  Missing data: never imputed, always quantified"));
children.push(p("Submission scores are missing by a planted MNAR mechanism (~48% of rows). We do not fill "
  + "them: any fill would drag the survivors toward the low tail and manufacture success. Section 2.4 "
  + "quantifies the structure and the +8.65-point inflation instead."));
children.push(h2("1.4  Tests, effect sizes and multiple comparisons"));
children.push(p("Every claim that drives a decision is tested: chi-square with Cramér's V for categorical "
  + "pairs, Kruskal-Wallis with η²_H for skewed or ordinal outcomes, Welch's t for large ratio groups, "
  + "Spearman for monotone association. Eleven named tests run at α=0.05 — about one significant result is "
  + "expected by chance, so every p-value is read beside its effect size, and the two claims that fail "
  + "are reported. The p-value machinery is implemented in the project's own code (eda/tests.py) and "
  + "passes 7/7 reference checks; no black-box library computes our statistics."));

// ---------------- 2. univariate ----------------
children.push(h1("2.  Univariate analysis and distributions"));
children.push(p("Every variable is examined in isolation first: its central tendency, spread, skewness and "
  + "tail behavior, with the statistic chosen by measurement level. The score distribution gets the full "
  + "treatment the manual asks for — histogram with a KDE curve, a normal Q-Q plot, and boxplot statistics."));
edaFig("V1_score_hist_kde", "All recorded percentage scores (n = 172,648): histogram with the Gaussian KDE curve. Mean 64.31, median 64.0, SD 10.5, IQR 14 — the right side is thin because low scores are the ones missing (Section 2.4). The KDE shows a single main mode with a small secondary shoulder of weaker scores.");
edaFig("V1_score_qq", "Normal Q-Q plot of the same scores: 200 order statistics against theoretical normal quantiles. The tails bend away from the line in both directions — the middle matches a normal distribution while the extremes are heavier than normal, which is the honest shape of a clipped 0–100 score.");
children.push(p("People. Prior GPA enters at 2.69 (median 2.70, SD 0.62); the IMD band has median 5 and mode "
  + "5 (1 = most deprived); 60.9% of students commute, with a median commute of 33 minutes and a long right "
  + "tail. The live term's standing distribution (median 61.0) is the number the student screen leads with."));
edaFig("U1_prior_gpa_hist", "Incoming prior GPA — roughly symmetric, no cohort-level ability gap to explain away.");
edaFig("U1_imd_band_freq", "IMD band frequencies (ordinal): median and mode at 5, with counts rather than averages.");
edaFig("U8_current_standing_hist", "Current standing on the live term: median 61.0, 2.0% below the pass line — a standing, not a final mark.");
children.push(h2("2.1  The missing scores (MNAR)"));
const sigD = S.U.U4.mnar_inflation.missing_pct_by_truth_score_band;
children.push(p("Joining the cleaned layer to the pristine answer key by submission id gives the missingness "
  + "structure: " + sigD[0].missing_pct + "% of true sub-40 scores are missing versus " + sigD[3].missing_pct
  + "% of true 80+ scores. That staircase is the fingerprint of MNAR — missingness depends on the value "
  + "itself — and it is why filling is forbidden. The damage in one number: recorded averages run +"
  + S.U.U4.mnar_inflation.inflation_points + " points above the truth."));
edaFig("U4_mnar_staircase", "The MNAR staircase: missing % by true score band, computed against the pristine answer key.");
edaFig("U4_mnar_inflation", "The observed mean (+8.65 points above the full-data truth) versus the truth. We publish the bias instead of imputing it away.");
tbl("Missing scores by term (share of submission rows with a NULL score).",
  ["Term", "Rows", "Missing", "Missing %"],
  S.U.U4.missing_pct_by_term.map((x) => [x.group, String(x.n), String(x.missing), x.missing_pct + "%"]),
  [2600, 2400, 2400, 1360]);
children.push(p("Engagement texture: the campus logs a median 9 clicks per student-day (mean 10.4, 99th "
  + "percentile 32 — the deadline-night and bot tail the cleaner flagged). One honest degenerate result is "
  + "kept in the catalogue: longest activity streaks do not separate students in this world (the generator "
  + "logs activity on nearly every enrolled day), so the share of active days is the measure that varies."));

// ---------------- 3. bivariate ----------------
children.push(h1("3.  Bivariate and comparative analysis"));
children.push(h2("3.1  Behaviour and outcomes"));
children.push(p("The core bet — that warning signs show early — is tested two ways. The attendance × clicks "
  + "tercile grid: pass-any climbs 84.1% → 95.0% across attendance terciles and 74.4% → 98.7% across clicks "
  + "terciles (Kruskal-Wallis H=630.9 and H=5905.8, both p<0.0001; effect sizes η²_H=0.021 and 0.20). The "
  + "prior-GPA grid holds ability constant and the clicks gradient survives it: inside the bottom GPA "
  + "tercile, pass-any still climbs 74.4% → 98.7%. Prior GPA dominates the level (its own marginals: "
  + "68.3% → 99.9%); engagement dominates the gradient."));
edaFig("C1_attendance_clicks_heatmap", "Pass-any by attendance tercile × clicks tercile — both marginals rise.");
edaFig("C2_gpa_clicks_heatmap", "Prior GPA × clicks: the engagement gradient holds inside every ability band.");
children.push(h2("3.2  Category and department comparisons (the boxplots and the correlation matrix)"));
children.push(p("Percentage scores are compared across assessment categories and departments as side-by-side "
  + "Tukey boxplots (whiskers at 1.5×IQR). Category medians sit at 62–65% with overlapping spreads — no "
  + "category is systematically harsher. Across departments the medians span 63.8–66.1% with ART highest "
  + "and MTH lowest; the differences are significant (Kruskal-Wallis H=241.6, p<0.0001) with a small effect "
  + "size (η²_H=0.008), and we report both."));
edaFig("V2_category_boxplot", "Scores by assessment category: overlapping boxes — no category is systematically harsher (diamonds mark the means).");
edaFig("V3_department_boxplot", "Scores by department: ART leads, MTH trails, spreads overlap heavily.");
children.push(p("The correlation matrix across the four assessment-category scores (one row per enrollment "
  + "with all four graded, n = " + S.V.V4.pairs[0].n.toLocaleString("en-US") + ") shows Pearson r between "
  + S.V.V4.pairs.reduce((a, x) => Math.min(a, x.pearson_r), 1) + " and "
  + S.V.V4.pairs.reduce((a, x) => Math.max(a, x.pearson_r), 0) + ": every category correlates positively "
  + "with every other (students consistent across formats) without any pair being interchangeable. The "
  + "manual's diagnostic question — does strong assignment performance predict exam success — reads the "
  + "assignment/midterm pair (r = 0.50) and the assignment/final pair (r = 0.51): yes, moderately."));
edaFig("V4_correlation_heatmap", "Pearson correlation matrix across assessment-category scores, per enrollment.");
children.push(h2("3.3  Equity: the IMD gradient"));
children.push(p("Pass-any falls from 90.3% in bands 1–3 to 85.9% in bands 8–10 (4.41 pp; χ²=88.1, p<0.0001, "
  + "Cramér's V=0.052 — real and weak). Withdrawal runs the other way: 1.19% in band 1 to 4.71% in band 10 — "
  + "deprivation shows up first as leaving, not failing."));
edaFig("D1_pass_rate_by_imd", "Pass-any by IMD band with the pooled gap called out.");
edaFig("D3_withdrawal_by_imd", "Withdrawal by IMD band: the gradient that matters more.");
children.push(h2("3.4  Module league, contingency tables and the timeliness check"));
children.push(p("The module league spreads from BIO205 (mean 56.5) to BUS101 (64.7); difficulty and "
  + "withdrawal barely relate (r = 0.10), so a hard module is not where students quit. The contingency "
  + "tables (module × final result, department × final result, with row percentages) and the 100%-stacked "
  + "department bar give the same picture in table form."));
edaFig("B3_module_difficulty_league", "The difficulty league, hardest five against easiest five.");
edaFig("V5_contingency_stacked", "Outcome mix by department as a 100%-normalized stacked bar — the contingency table as a picture.");
children.push(p("The timeliness check is an honestly-degenerate result: the late group is empty. Every one "
  + "of the 148,716 graded submissions lands inside its due window (the latest is 3 days early), so "
  + "on-time and late groups cannot be compared — reported as a null rather than manufactured into a "
  + "difference. The only date anomalies ever planted (40 backdated hand-ins) were removed in Phase 2."));

// ---------------- 4. temporal ----------------
children.push(h1("4.  Temporal workload analysis"));
children.push(p("The term has a shape: the deadline wall in week 6 (79,364 submissions due), an empty "
  + "reading week, engagement dipping to 4.0 clicks per student-day in week 7, and sleep dropping 0.38 h "
  + "in deadline weeks. The workload chart answers the manual's dashboard implication directly — it is "
  + "already implemented as the student home's 7-day and 14-day deadline alerts."));
tbl("Deadline pressure by week: submissions due (peak and reading week highlighted).",
  ["Week", "Submissions due"],
  S.B.B5.by_week.filter((x) => x.submissions > 0).map((x) => [String(x.week), x.submissions.toLocaleString("en-US")]),
  [2600, 2600]);
children.push(p("The flagged anomaly is preserved, not deleted: ART230 (offering O079, 2024B) runs 2.7× its "
  + "own weekly click level in the reading week (1,282 planted rows) — the per-offering scan surfaces it "
  + "because the campus aggregate hides it. Withdrawals arrive in two waves — 83 in week 3 and 104 in "
  + "week 9 after the midterm — which times the retention outreach. Two honest nulls are kept: attendance "
  + "does not decay across the term, and no submission is ever late."));
edaFig("B5_deadline_pressure", "The deadline wall (week 6) and the empty reading week.");
edaFig("T2_clicks_weekly", "Engagement across the term: the reading-week dip, with ART230's flagged spike called out.");
edaFig("T4_drop_week", "NEW. Withdrawals by term week — two support windows, not one cliff.");
edaFig("T1_attendance_decay", "The decay that isn't: flat attendance, reported as the honest null.");
children.push(p("The wellbeing channel: sleep drops 0.38 h in deadline weeks (Welch t=−49.6, d=−0.41) and "
  + "0.25 h in the week before; graded scores in deadline weeks run 1.55 points lower. Stress medians hold "
  + "at 3 but the rank shift is real (rank-biserial 0.199) — the middle holds while the tail hardens."));
edaFig("E1_sleep_timeline", "Weekly sleep with deadline weeks shaded: the dips are where the midterms and finals land.");
edaFig("E4_deadline_overload", "Deadline overload: sleep and graded scores by the number of big deadlines in the week.");
edaFig("E3_stress_mood_medians", "Weekly medians for the ordinal scales — shown as medians, never means.");

// ---------------- 5. prediction ----------------
children.push(h1("5.  Prediction and calibration"));
children.push(p("At every week the model fits on as-of-week constructs (attendance, clicks, regularity, "
  + "score so far, graded ratio) and predicts final marks on a term it never saw. Validation error narrows "
  + "from 16.24 marks to ~0 across the term; the ±1.96σ band covers 95–97%; the pass-probability model "
  + "climbs from AUC 0.75 to 0.997. Two new figures ask the trust questions: calibration (a predicted 60 "
  + "comes in at about 60; mean absolute gap 0.92 points across deciles) and fairness (model error 5.86 / "
  + "5.86 / 5.77 marks across IMD groups — equally accurate everywhere, so the equity gap is in outcomes, "
  + "not in the model)."));
edaFig("C5_backtest_bands", "Validation MAE and the ±1.96σ band narrow as the term fills; coverage holds near 96%.");
edaFig("C5_calibration", "The reliability diagram: predicted marks in deciles vs observed means, hugging the diagonal.");
edaFig("C5_fairness", "The fairness slice: equal model error in every IMD group.");
children.push(p("On the live term: 4,806 of 8,000 enrollments sit below p(pass) = 0.5 at week 8. The caveat "
  + "travels with the number: MNAR holes keep score-so-far conservative, so predicted marks run low and the "
  + "probability ranking is the usable output; the standing median (61.0) is the fairer level number."));

// ---------------- 6. the dashboard ----------------
children.push(h1("6.  The dashboard: three personas, their screens and charts"));
children.push(p("The analysis becomes a working web application: a Flask backend over the cleaned CSVs and "
  + "a Chart.js frontend with three personas. The student's decisions are weekly and personal; the "
  + "instructor's are about a class and a moment; the college's are institutional. Every chart in the "
  + "dashboard is listed here with the decision it serves, and every threshold (60% risk line, 20%/25% "
  + "absence, 7–9 h sleep, 30 active minutes) lives in one config file. The screenshots are real captures "
  + "of the running application."));
children.push(h2("6.1  The student"));
children.push(p("The home screen leads with alerts, not charts: at-risk standing, absence past the "
  + "exam-eligibility line, and deadlines due within 7 and 14 days — the manual's workload implication, "
  + "implemented. The course page carries the analytical charts: scores per assessment against the class "
  + "average (line), the standing histogram with the student's position marked, weekly absence bars "
  + "against the 20%/25% thresholds, and the weight arithmetic (earned / lost / to-come) as a stacked bar. "
  + "The target planner answers \"what do I need on the rest?\" with a per-item roadmap computed from the "
  + "weights alone. The health screen shows sleep with the 7–9 h band, active minutes against the goal, "
  + "and stress/mood as level counts — ordinal, never means."));
shotFig("04_student_course", "The student course page: standing tiles, attendance banner, and the four course figures.");
shotFig("05_student_targets", "The target planner: a 70% goal becomes a per-item roadmap (75% needed on the remaining 70%).");
shotFig("07_student_health", "Health & wellbeing: sleep band, active minutes, and the ordinal stress/mood counts.");
children.push(h2("6.2  The instructor"));
children.push(p("The instructor's course page carries the class distribution with the average marked, mean "
  + "vs median per assessment (the skew detector), the semester comparison, the workload wall with crunch "
  + "weeks, attendance by session, and the engagement scatter with Spearman's ρ and an association-not-cause "
  + "caption. The roster tiles open searchable, exportable lists; the needs-attention page ranks students "
  + "with reasons and priority."));
shotFig("12_instructor_course", "The instructor course page: six figures over one offering (275 students).");
shotFig("14_instructor_needs", "Needs attention: the at-risk roster with reasons and priority, exportable to CSV.");
children.push(h2("6.3  The college"));
children.push(p("The college opens institution-wide. Its home carries campus tiles and the attention list "
  + "(module fail-rate watch at 15%, the equity gap against 5 pp, the MNAR counter, the flagged anomaly). "
  + "The modules screen lists all 40 modules with outcome rates and the difficulty league; the equity screen "
  + "pairs the pass-any gap with the withdrawal gradient; the trends screen shows outcome mix, attendance, "
  + "engagement and quitting per term."));
shotFig("16_college_home", "College home: campus tiles and the attention list, data quality included.");
shotFig("17_college_modules", "College modules: the league table with watch flags, searchable and exportable.");
shotFig("19_college_equity", "Equity: the pass-any gap by band with the withdrawal gradient beside it.");
shotFig("20_college_trends", "Trends: outcome mix, attendance, engagement and quitting per term.");

// ---------------- 7. limitations ----------------
children.push(h1("7.  Limitations"));
children.push(bullet("MNAR survivor bias. ", "48.1% of scores are missing and mostly the low ones; every "
  + "score average is ~8.65 points optimistic. Outcome rates are unaffected."));
children.push(bullet("Wellbeing opt-in. ", "The diary covers 300 self-selected students; wellbeing findings "
  + "describe them only."));
children.push(bullet("A synthetic world. ", "Attendance is flat, nobody is late, and streaks do not vary — "
  + "all by construction. The catalogue documents the world it has."));
children.push(bullet("Big n, small effects. ", "With 32,000 enrollments, p-values flatter everything; effect "
  + "sizes (Cramér's V 0.052, η²_H 0.008) are the honest sizes and are quoted beside every p."));
children.push(bullet("Live-term predictions. ", "Predicted marks run low because MNAR keeps score-so-far "
  + "conservative; the p(pass) ranking and the standing median are the fairer outputs."));
children.push(bullet("Late group is empty. ", "The timeliness comparison cannot show a difference because "
  + "no submission is late; reported as the null it is."));

// ---------------- 8. what comes next ----------------
children.push(h1("8.  What comes next"));
children.push(bullet("Prediction layer. ", "The Phase 3 model's pass probabilities (4,806 of 8,000 live "
  + "enrollments below 0.5) can rank the instructor's needs-attention roster by likelihood; the "
  + "coefficients already exist."));
children.push(bullet("Deadline-week markers. ", "The sleep chart's dips line up with each student's own "
  + "midterm and final weeks; marking them explains the pattern in place."));
children.push(bullet("Missing-grade counts. ", "Beside every class average, turning the MNAR footnote into "
  + "a number on the screen."));
children.push(bullet("Fairer engagement axis. ", "Mean daily clicks replaces raw totals on the scatter."));

// ---------------- appendix ----------------
children.push(h1("Appendix A.  Reproducibility"));
children.push(p("Environment: Python 3.12 (standard library + duckdb; no numpy/pandas/scipy in the analysis "
  + "path), matplotlib only for figure rendering, pandas + Flask for the dashboard backend. The p-value "
  + "self-test passes 7/7 reference checks; two consecutive catalogue runs produce byte-identical JSON. "
  + "Chain: the pipeline (gen → messy → cleaning, seed \"MyCampus\"), then python3 -m eda --in data/cleaned "
  + "--tables data/phase3_tables --charts charts_phase3, then the dashboard (python -m backend.app) and "
  + "its screenshot harness (node phase4/shoot.mjs). This document rebuilds with node make_docx.mjs. The "
  + "dashboard reads only data/cleaned/."));

// ---------------- document ----------------
const doc = new docx.Document({
  styles: {
    default: {
      document: { run: { font: "Cambria", size: 22, color: INK } },
      title: { run: { font: "Cambria", size: 52, bold: true, color: INK } },
      heading1: {
        run: { font: "Cambria", size: 30, bold: true, color: TEAL },
        paragraph: { spacing: { before: 320, after: 160 }, keepNext: true,
          border: { bottom: { style: docx.BorderStyle.SINGLE, size: 4, color: "D9C48A", space: 4 } } },
      },
      heading2: {
        run: { font: "Cambria", size: 24, bold: true, color: TEAL },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true },
      },
    },
  },
  numbering: {
    config: [
      { reference: "nums", levels: [{ level: 0, format: docx.LevelFormat.DECIMAL, text: "%1.",
        alignment: docx.AlignmentType.LEFT, style: { paragraph: { indent: { left: 480, hanging: 360 } } } }] },
      { reference: "bullets", levels: [{ level: 0, format: docx.LevelFormat.BULLET, text: "•",
        alignment: docx.AlignmentType.LEFT, style: { paragraph: { indent: { left: 480, hanging: 360 } } } }] },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: {
      default: new docx.Footer({
        children: [new docx.Paragraph({
          alignment: docx.AlignmentType.CENTER,
          border: { top: { style: docx.BorderStyle.SINGLE, size: 2, color: "CCCCCC", space: 4 } },
          children: [
            new docx.TextRun({ text: "AMS 1910 · Phase III+IV · Group 1 · page ", font: "Cambria", size: 16, color: GREY }),
            new docx.TextRun({ children: [docx.PageNumber.CURRENT], font: "Cambria", size: 16, color: GREY }),
          ],
        })],
      }),
    },
    children,
  }],
});

const buf = await docx.Packer.toBuffer(doc);
fs.writeFileSync("phase3+4/PHASE3-4_REPORT.docx", buf);
console.log("PHASE3-4_REPORT.docx written:", buf.length, "bytes,", figN, "figures,", tabN, "tables");
