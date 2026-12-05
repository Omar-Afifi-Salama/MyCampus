// make_docx.mjs — the merged Phase 3+4 report (AMS 1910 manual structure):
// cover page + table of contents + contributions statement + executive
// summary + methodology + univariate/bivariate/temporal analysis with
// dashboard translations + the dashboard's own visualizations + limitations.
// Figures: charts_phase3/ (EDA) and phase4/screenshots/ (live dashboard).
import * as fs from "fs";
import * as path from "path";
import { fileURLToPath } from "url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "..");  // repo root
const HERE = path.dirname(fileURLToPath(import.meta.url));

import * as docx from "docx";

const TEAL = "2E4057", INK = "1a1a1a", GREY = "666666", LIGHT = "EEF2F7", ACCENT = "E69F00";
const EDA = path.join(ROOT, "charts_phase3");
const SHOTS = path.join(ROOT, "reports/builders/phase4/screenshots");

const S = JSON.parse(fs.readFileSync(path.join(ROOT, "data/phase3_summary.json"), "utf8"));
const pngSize = (file) => {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
};

let figN = 0, tabN = 0;
const FIGS = [], TABS = [];
const children = [];

// two-pass ToC support: page numbers are extracted from the built PDF and
// stored in phase3+4/pages.json; pass 1 renders "—", pass 2 fills them in.
let PAGES = { toc: {}, figs: {} };
try { PAGES = JSON.parse(fs.readFileSync(path.join(HERE, "pages.json"), "utf8")); } catch {}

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
  FIGS.push({ n: figN, caption });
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
// one dashboard chart canvas: image + numbered title; explanation follows as text
const chart = (name, title, explanation) => {
  figN += 1;
  FIGS.push({ n: figN, caption: title });
  const file = path.join(SHOTS, name + ".png");
  const { w, h } = pngSize(file);
  const scale = Math.min(470 / w, 1);
  children.push(h2(`Chart ${figN}: ${title}`));
  children.push(new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { before: 60, after: 40 },
    keepNext: true,
    children: [new docx.ImageRun({
      type: "png", data: fs.readFileSync(file),
      transformation: { width: Math.round(w * scale), height: Math.round(h * scale) },
    })],
  }));
  children.push(p(explanation));
};

const tbl = (caption, headers, rows, widths) => {
  tabN += 1;
  TABS.push({ n: tabN, caption });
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

// ---------------- cover page + table of contents (built last: needs pages) ----
function buildFront() {
const front = [];
front.push(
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
      ["Omar Afifi", "202500344", "Code and dashboard build; helped in both the EDA and the visualizations"],
      ["Mohamed Sherif", "202500409", "Exploratory data analysis"],
      ["Doaa Mostafa", "202302673", "Visualization design"],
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
    children: [new docx.TextRun({ text: "Instructor: Dr. Yahia Tohamy      |      Submission: 26 November 2026", font: "Cambria", size: 20, color: GREY })] }),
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

// ---------------- table of contents (page numbers from pages.json, pass 2) ----
front.push(h1("Table of contents"));
const tocEntries = [
  ["Individual contributions statement"],
  ["Executive summary"],
  ["1.  Methodology and statistical rules"],
  ["1.1  Data source and layers"],
  ["1.2  Measurement levels drive the statistics"],
  ["1.3  Missing data: never imputed, always quantified"],
  ["1.4  Tests, effect sizes and multiple comparisons"],
  ["2.  Univariate analysis and distributions"],
  ["2.1  The missing scores (MNAR)"],
  ["3.  Bivariate and comparative analysis"],
  ["3.1  Behaviour and outcomes"],
  ["3.2  Category and department comparisons"],
  ["3.3  Equity: the IMD gradient"],
  ["3.4  Module league, contingency tables and the timeliness check"],
  ["4.  Temporal workload analysis"],
  ["5.  Prediction and calibration"],
  ["6.  The dashboard: three personas, their charts"],
  ["6.1  The student's charts"],
  ["6.2  The health charts"],
  ["6.3  The instructor's charts"],
  ["6.4  The roster and teaching history"],
  ["6.5  The college's charts"],
  ["7.  Limitations"],
];
for (const [label] of tocEntries) {
  const pgn = PAGES.toc[label];
  front.push(new docx.Paragraph({
    tabStops: [{ type: docx.TabStopType.RIGHT, position: 8780, leader: docx.LeaderType.DOT }],
    spacing: { after: 40 },
    children: [new docx.TextRun({ text: label + "\t" + (pgn ? "p. " + pgn : ""), font: "Cambria", size: 22, color: INK })],
  }));
}
front.push(new docx.Paragraph({ children: [new docx.PageBreak()] }));
front.push(h1("Figures and tables"));
const figIdxRows = [
  ...FIGS.map((f) => ["Fig. " + f.n, f.caption.slice(0, 78) + (f.caption.length > 78 ? "…" : ""), PAGES.figs[String(f.n)] ? "p. " + PAGES.figs[String(f.n)] : "—"]),
  ...TABS.map((t) => ["Tab. " + t.n, t.caption.slice(0, 78) + (t.caption.length > 78 ? "…" : ""), PAGES.tabs[String(t.n)] ? "p. " + PAGES.tabs[String(t.n)] : "—"]),
];
const idxCols = [900, 6080, 1800];
front.push(new docx.Table({
  columnWidths: idxCols,
  width: { size: idxCols.reduce((a, b) => a + b, 0), type: docx.WidthType.DXA },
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
      children: ["Figure", "Caption", "Page"].map((htext, i) => new docx.TableCell({
        width: { size: idxCols[i], type: docx.WidthType.DXA },
        shading: { type: docx.ShadingType.CLEAR, fill: LIGHT },
        margins: { top: 60, bottom: 60, left: 90, right: 90 },
        children: [new docx.Paragraph({
          children: [new docx.TextRun({ text: htext, font: "Cambria", size: 19, bold: true, color: TEAL })],
        })],
      })),
    }),
    ...figIdxRows.map((row) => new docx.TableRow({
      children: row.map((cell, i) => new docx.TableCell({
        width: { size: idxCols[i], type: docx.WidthType.DXA },
        margins: { top: 50, bottom: 50, left: 90, right: 90 },
        children: [new docx.Paragraph({
          children: [new docx.TextRun({ text: String(cell), font: "Cambria", size: 19, color: INK })],
        })],
      })),
    })),
  ],
}));
front.push(new docx.Paragraph({ children: [new docx.PageBreak()] }));
return front;
}

// ---------------- contributions statement ----------------

// ---------------- contributions statement ----------------
children.push(h1("Individual contributions statement"));
tbl("Individual contributions to Phase III+IV (per the manual's accountability table).",
  ["Student", "Role and specific contributions"],
  [
    ["Omar Afifi", "Shared code and dashboard build: parts of the data pipeline, the Flask/Chart.js application and the report harness. Helped across both the EDA and the visualizations."],
    ["Mohamed Sherif", "Exploratory data analysis: distributions and their interpretations, the behaviour-outcome and equity comparisons, the temporal analysis, and the statistical testing layer."],
    ["Doaa Mostafa", "Visualization design: chart-type selection, formatting and accessibility, the visual catalogue, and the dashboard walkthrough in Section 6."],
  ],
  [2200, 6580]);

// ---------------- executive summary ----------------
children.push(h1("Executive summary"));
children.push(p("We analyzed a synthetic multi-tier campus dataset (seed \"MyCampus\", 12 tables, 5.2 million "
  + "rows after cleaning) across four completed terms and one live term frozen at week 8, and built the "
  + "dashboard the analysis points to. Seven findings carry the work:"));
children.push(bullet("Engagement is the strongest behavioral signal. ", "Pass-any climbs 92.9% → 100.0% across "
  + "engagement terciles and the gradient survives inside every prior-GPA band (H=7758.6, p<0.0001, η²_H=0.24)."));
children.push(bullet("The missing scores are a directed bias, not noise. ", "15.7% of submission scores are "
  + "missing, and missingness depends on the value itself: 95.9% of true sub-40 scores vanished vs 0.6% of true "
  + "80+. Recorded averages run +3.17 points high. We never fill them."));
children.push(bullet("Prediction works and is honest. ", "Validation error narrows from 16.24 marks (week 1) "
  + "with the band covering ~94–95% of the term; a predicted 60 comes in at about 60 (mean calibration gap 1.4 points)."));
children.push(bullet("The equity gap is real but small. ", "Bands 8–10 pass at 96.7% vs 98.3% for bands 1–3 "
  + "(1.53 pp, Cramér's V 0.032) — and the model predicts equally well in every band, so the gap is in outcomes."));
children.push(bullet("Deadlines cost sleep and marks. ", "Deadline weeks: −0.38 h sleep (d=−0.41) and −2.0 "
  + "graded points in the same weeks."));
children.push(bullet("Departments differ, modestly. ", "Pass-any spans 97.3% (MTH) to 97.9% (ART); the effect "
  + "size is small (η²_H=0.010) and is reported with its size attached."));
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
children.push(p("Submission scores are missing by a planted MNAR mechanism (~16% of rows). We do not fill "
  + "them: any fill would drag the survivors toward the low tail and manufacture success. Section 2.4 "
  + "quantifies the structure and the +3.17-point inflation instead."));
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
edaFig("V1_score_hist_kde", "All recorded percentage scores (n = 280,714): histogram with the Gaussian KDE curve. Mean 75.73, median 75.0, SD 11.9, IQR 17 — the left side is thin because true sub-40 scores are almost all missing (the MNAR staircase, Section 2.4). The KDE shows a single main mode near 75–85 with a short left tail.");
edaFig("V1_score_qq", "Normal Q-Q plot of the same scores: 200 order statistics against theoretical normal quantiles. The tails bend away from the line in both directions — the middle matches a normal distribution while the extremes are heavier than normal, which is the honest shape of a clipped 0–100 score.");
children.push(p("People. Prior GPA enters at 2.69 (median 2.70, SD 0.62); the IMD band has median 5 and mode "
  + "5 (1 = most deprived); 60.9% of students commute, with a median commute of 33 minutes and a long right "
  + "tail. The live term's standing distribution (median 73.2) is the number the student screen leads with."));
edaFig("U1_prior_gpa_hist", "Incoming prior GPA — roughly symmetric, no cohort-level ability gap to explain away.");
edaFig("U1_imd_band_freq", "IMD band frequencies (ordinal): median and mode at 5, with counts rather than averages.");
edaFig("U8_current_standing_hist", "Current standing on the live term: median 73.2, 0.3% below the pass line — a standing, not a final mark.");
children.push(h2("2.1  The missing scores (MNAR)"));
const sigD = S.U.U4.mnar_inflation.missing_pct_by_truth_score_band;
children.push(p("Joining the cleaned layer to the pristine answer key by submission id gives the missingness "
  + "structure: " + sigD[0].missing_pct + "% of true sub-40 scores are missing versus " + sigD[3].missing_pct
  + "% of true 80+ scores. That staircase is the fingerprint of MNAR — missingness depends on the value "
  + "itself — and it is why filling is forbidden. The damage in one number: recorded averages run +"
  + S.U.U4.mnar_inflation.inflation_points + " points above the truth."));
edaFig("U4_mnar_staircase", "The MNAR staircase: missing % by true score band, computed against the pristine answer key.");
edaFig("U4_mnar_inflation", "The observed mean (+3.17 points above the full-data truth) versus the truth. We publish the bias instead of imputing it away.");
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
  + "tercile grid: pass-any climbs 94.9% → 99.7% across attendance terciles and 92.9% → 100.0% across clicks "
  + "terciles (Kruskal-Wallis H=630.9 and H=7758.6, both p<0.0001; effect sizes η²_H=0.021 and 0.24). The "
  + "prior-GPA grid holds ability constant and the clicks gradient survives it: inside the bottom GPA "
  + "tercile, pass-any still climbs 92.9% → 100.0%. Prior GPA dominates the level (its own marginals: "
  + "93.9% → 99.9%); engagement dominates the gradient."));
edaFig("C1_attendance_clicks_heatmap", "Pass-any by attendance tercile × clicks tercile — both marginals rise.");
edaFig("C2_gpa_clicks_heatmap", "Prior GPA × clicks: the engagement gradient holds inside every ability band.");
children.push(h2("3.2  Category and department comparisons (the boxplots and the correlation matrix)"));
children.push(p("Percentage scores are compared across assessment categories and departments as side-by-side "
  + "Tukey boxplots (whiskers at 1.5×IQR). Category medians sit at 73–77% with overlapping spreads — no "
  + "category is systematically harsher. Across departments the medians span 74.0–77.0% with ART highest "
  + "and MTH lowest; the differences are significant (Kruskal-Wallis H=317.7, p<0.0001) with a small effect "
  + "size (η²_H=0.010), and we report both."));
edaFig("V2_category_boxplot", "Scores by assessment category: overlapping boxes — no category is systematically harsher (diamonds mark the means).");
edaFig("V3_department_boxplot", "Scores by department: ART leads, MTH trails, spreads overlap heavily.");
children.push(p("The correlation matrix across the four assessment-category scores (one row per enrollment "
  + "with all four graded, n = " + S.V.V4.pairs[0].n.toLocaleString("en-US") + ") shows Pearson r between "
  + S.V.V4.pairs.reduce((a, x) => Math.min(a, x.pearson_r), 1) + " and "
  + S.V.V4.pairs.reduce((a, x) => Math.max(a, x.pearson_r), 0) + ": every category correlates positively "
  + "with every other (students consistent across formats) without any pair being interchangeable. The "
  + "manual's diagnostic question — does strong assignment performance predict exam success — reads the "
  + "assignment/midterm pair (r = 0.61) and the assignment/final pair (r = 0.60): yes, moderately."));
edaFig("V4_correlation_heatmap", "Pearson correlation matrix across assessment-category scores, per enrollment.");
children.push(h2("3.3  Equity: the IMD gradient"));
children.push(p("Pass-any falls from 98.3% in bands 1–3 to 96.7% in bands 8–10 (1.53 pp; χ²=33.7, p<0.0001, "
  + "Cramér's V=0.032 — real and weak). Withdrawal runs the other way: 1.19% in band 1 to 4.71% in band 10 — "
  + "deprivation shows up first as leaving, not failing."));
edaFig("D1_pass_rate_by_imd", "Pass-any by IMD band with the pooled gap called out.");
edaFig("D3_withdrawal_by_imd", "Withdrawal by IMD band: the gradient that matters more.");
children.push(h2("3.4  Module league, contingency tables and the timeliness check"));
children.push(p("The module league spreads from BIO205 (engineered mark 54.6) to BUS101 (72.7); difficulty and "
  + "withdrawal barely relate (r = 0.09), so a hard module is not where students quit. The contingency "
  + "tables (module × final result, department × final result, with row percentages) and the 100%-stacked "
  + "department bar give the same picture in table form."));
edaFig("B3_module_difficulty_league", "The difficulty league, hardest five against easiest five.");
edaFig("V5_contingency_stacked", "Outcome mix by department as a 100%-normalized stacked bar — the contingency table as a picture.");
children.push(p("The timeliness check is an honestly-degenerate result: the late group is empty. Every one "
  + "of the 280,714 graded submissions lands inside its due window (the latest is 3 days early), so "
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
  + "0.25 h in the week before; graded scores in deadline weeks run 2.0 points lower. Stress medians hold "
  + "at 3 but the rank shift is real (rank-biserial 0.199) — the middle holds while the tail hardens."));
edaFig("E1_sleep_timeline", "Weekly sleep with deadline weeks shaded: the dips are where the midterms and finals land.");
edaFig("E4_deadline_overload", "Deadline overload: sleep and graded scores by the number of big deadlines in the week.");
edaFig("E3_stress_mood_medians", "Weekly medians for the ordinal scales — shown as medians, never means.");

// ---------------- 5. prediction ----------------
children.push(h1("5.  Prediction and calibration"));
children.push(p("At every week the model fits on as-of-week constructs (attendance, clicks, regularity, "
  + "score so far, graded ratio) and predicts final marks on a term it never saw. Validation error narrows "
  + "from 16.24 marks to ~0 across the term; the ±1.96σ band covers ~94–95%; the pass-probability model "
  + "climbs from AUC 0.80 to 0.99. Two new figures ask the trust questions: calibration (a predicted 60 "
  + "comes in at about 60; mean absolute gap 1.4 points across deciles) and fairness (model error 4.4 / "
  + "4.6 / 5.0 marks across IMD groups — equally accurate everywhere, so the equity gap is in outcomes, "
  + "not in the model)."));
edaFig("C5_backtest_bands", "Validation MAE and the ±1.96σ band narrow as the term fills; coverage holds near 96%.");
edaFig("C5_calibration", "The reliability diagram: predicted marks in deciles vs observed means, hugging the diagonal.");
edaFig("C5_fairness", "The fairness slice: equal model error in every IMD group.");
children.push(p("On the live term: 1,120 of 8,000 enrollments sit below p(pass) = 0.5 at week 8. The caveat "
  + "travels with the number: MNAR holes keep score-so-far conservative, so predicted marks run low and the "
  + "probability ranking is the usable output; the standing median (73.2) is the fairer level number."));

// ---------------- 6. the dashboard ----------------
children.push(h1("6.  The dashboard: three personas, their charts"));
children.push(p("The analysis becomes a working web application: a Flask backend over the cleaned CSVs and "
  + "a Chart.js frontend with three personas. Every chart in the dashboard is shown here on its own — why "
  + "that chart type, what it shows in the captured views, and the decision it serves. The college persona "
  + "is institution-wide and opens without a sign-in; the student and instructor sign in by ID. All "
  + "thresholds (60% risk line, 20%/25% absence, 7–9 h sleep, 30 active minutes) live in one config file, "
  + "and every chart carries its own honesty note where it needs one."));

children.push(h2("6.1  The student's charts"));
children.push(p("The student's decisions are weekly and personal: should I worry about this course, can I "
  + "still reach my target, am I sleeping enough. The captured student is enrolled in BUS205 Marketing with "
  + "a standing of 73.0% against a class average of 70.6% — a realistic in-between case, exactly where a "
  + "dashboard has to be useful."));
chart("student_course_f1", "Your score per assessment vs the class average",
  "A line for the student over a dashed class-average line, ordered by due week — a line because the "
  + "question is trajectory across the term, not a one-off ranking. In the captured course the student's "
  + "quiz 1 (70%) started below the class mean, the midterm (83%) beat it, and assignment 2 (77%) settled "
  + "just above it: the drift happened early and was recovered. The class average rides along so the score "
  + "is always read relative to the cohort rather than in isolation. Serves the student's decision to "
  + "catch a slide while there is still weight left to recover it.");
chart("student_course_f2", "Where you stand in the class",
  "The class standing distribution as a histogram with the student's position marked by an orange line. "
  + "A percentile number alone hides the shape of the class: here the student (73.0%) sits just above the "
  + "mean (70.6%) in the tallest bin, ahead of about 60% of classmates, with the full spread running from "
  + "~37% to ~94%. The bins also show the trimmed low tail — few recorded standings below 40 — which is "
  + "the MNAR footprint visible in the student's own view.");
chart("student_course_f3", "Weekly absence rate",
  "Bars of missed sessions per week, orange when a week crosses the red line, on a 50% axis (relaxed this "
  + "phase from 0–100% so typical weeks read clearly). This student is the warning case: 35.7% absent "
  + "overall and a fully-missed week 6, which is why the red banner above the charts states the "
  + "consequence — past 25%, the final exam is at risk. The chart answers which weeks were missed, not "
  + "just how much in total.");
chart("student_course_f4", "Where your course weight stands",
  "One stacked bar of the course weight: earned (43.8), lost (0) and still-to-come (40.0). The point "
  + "is proportion — most of this course has not happened yet, so the standing is provisional and very "
  + "recoverable. A donut was considered and rejected: a single part-to-whole bar reads faster and lines "
  + "up with the target planner underneath it.");
chart("student_course_f5", "The target planner: pick a final mark, get a per-item roadmap",
  "Choosing a target (60/70/80/90) computes the average needed on the remaining weight and renders an "
  + "item-by-item roadmap: the score needed per item, the points it banks, and the running total. In the "
  + "capture, 70% needs a 66% average on the remaining 40%, and 90% is marked out of reach. It is a pure "
  + "frontend calculation from the assessment weights, so it responds instantly and cannot disagree with "
  + "the recorded grades — the honest version of a what-if simulator.");
chart("student_item_fa", "One assessment clicked: the class distribution with your score marked",
  "Clicking any assessment opens the class distribution for that item with the student's own score marked "
  + "in orange, plus a verdict that reads the class median. The framing adapts: a low median means the "
  + "item was hard for everyone and a below-average score is framed against that; a high median frames the "
  + "same score as a preparation problem. Same data, different sentence — which is the honest way to talk "
  + "about a grade.");
children.push(h2("6.2  The health charts"));
chart("health_f1", "Sleep hours per night",
  "A daily line with a stepped weekly average and the 7–9 h healthy band in orange. The stepped average is "
  + "the readable layer; the thin daily line stays visible so busy nights are not smoothed away. The "
  + "captured student averages 6.5 h with 24 of the last 30 nights under the band — a count, not a "
  + "judgement.");
chart("health_f2", "Active minutes per day",
  "The same construction for movement: daily active minutes against the 30-minute goal, with the weekly "
  + "average stepping through. 16 of the last 30 days were under the goal — the goal line makes the gap "
  + "readable without a single aggregate hiding it.");
chart("health_f3", "Days at each stress level",
  "Stress is ordinal 1–5, so the chart is a frequency count per level with the median in the caption — "
  + "never a mean, because a mean assumes a spacing the scale never declared. The counts also show the "
  + "tail: how many days sat at 4 or 5, which is where pressure actually shows.");
chart("health_f4", "Days at each mood level",
  "The same treatment for mood (1 = low, 5 = high). Showing stress and mood as twin frequency charts makes "
  + "their inverse relationship visible without computing a single mean — the two scales move against each "
  + "other, and the picture says so.");

children.push(h2("6.3  The instructor's charts"));
children.push(p("The instructor's decisions are about a class and a moment: who needs an email today, which "
  + "item was too hard, where next term's crunch weeks are. The captured course is COM230 Machine Learning: "
  + "275 active students, class average 75.0%, 139 students below that average, 62 at 25%+ absence, 4 "
  + "withdrawn."));
chart("icourse_f1", "Class grade distribution with the average marked",
  "The standing histogram of the whole class with the average marked by a vertical line. It is the first "
  + "honesty check for the instructor: the average (75.0%) plus the spread around it say more than "
  + "either alone, and the caption counts how many students sit below it (139).");
chart("icourse_f2", "Mean vs median per assessment",
  "Bars for the mean, a dashed line for the median, per graded item. The gap between the two is the skew "
  + "detector: when the median sits below the mean, low scores are pulling the tail. The caption suggests "
  + "re-teaching when the median falls below 60%.");
chart("icourse_f3", "This semester vs past semesters",
  "The course's average standing per term, with the instructor's own semesters shaded darker than "
  + "colleagues'. The question is cohort drift: is this semester different, or is the course itself "
  + "different? Past averages here sit at 74.9–77.2.");
chart("icourse_f4", "Workload: weight due per week",
  "Bars of assessment weight due each week with crunch weeks (≥30% due) in orange, plus a cumulative line. "
  + "It answers the planning question — where the term's pressure lands — and doubles as a check on the "
  + "assessment calendar: the reading week carries none.");
chart("icourse_f5", "Class attendance by session",
  "Stacked present/late/absent shares per session, with week/month/all tabs. In the captured month, "
  + "attendance holds near 85% with the late share visible as its own layer — the chart separates the "
  + "\"nearly on time\" students from the truly absent ones, which a single attendance rate would blur.");
chart("icourse_f6", "Platform clicks vs standing",
  "A scatter of total platform clicks against standing with a fitted line and Spearman's ρ = 0.35 in the "
  + "caption — students who use the platform more tend to score higher — and the caption states plainly "
  + "that this shows association, not cause. The evaluation notes a refinement: mean daily clicks would be "
  + "fairer to students with fewer logged days.");
chart("icourse_item_fa", "One assessment clicked: the item's distribution with the mean marked",
  "The item's class distribution with full summary statistics in the caption (n, mean, median, SD, range, "
  + "middle half), the below-50 count, and the non-submitter count. An instructor reads this before "
  + "deciding whether an item was unfair or the topic needs re-teaching.");
children.push(h2("6.4  The roster and teaching history"));
children.push(p("Not every decision needs a chart. The roster tiles open searchable lists — everyone, below "
  + "average, absent 25%+, upcoming items — each row clickable into the per-student view, each list "
  + "exportable to CSV. The needs-attention page collects the same rows across all of the instructor's "
  + "current courses with reasons and a priority level; for the captured course that is 275 active "
  + "students, 139 below the class average, 62 at 25%+ absence, each row carrying its reasons (\"standing "
  + "69.0%, 29% absent, recent drop in scores\")."));
chart("ihistory_f1", "Average standing and pass rate per semester",
  "Two lines over the instructor's terms: average standing and pass rate. The pass-rate line only fills "
  + "in once a semester's final results are out — the current term's points are present but incomplete, "
  + "and the chart says so rather than hiding them.");
chart("ihistory_f2", "Final results per semester",
  "Stacked counts of Distinction, Pass, Fail and Withdrawn per semester. Stacked counts, not percentages, "
  + "so a smaller cohort reads as a smaller bar instead of a fake-looking rate.");

children.push(h2("6.5  The college's charts"));
children.push(p("The college persona is institution-wide and opens without a sign-in. Its decisions are "
  + "slower and larger: where support goes, whether the college serves every band, how the campus is "
  + "changing. Its home screen leads with campus tiles (1,999 students this term, 40 courses, 97.6% "
  + "pass-any, 2.0% withdrawn, 84.8% attendance) and an attention list computed from thresholds: in the "
  + "curved world no module clears the 15% fail line (campus fail rate 0.4%), so the list keys off "
  + "below-50 standings and the equity gap against its 5 pp watch line, and the data-quality note — "
  + "15.7% of submission scores missing, the flagged ART230 anomaly preserved on purpose."));
chart("clmodules_fC1", "The difficulty league: hardest 5 (red) vs easiest 5 (green)",
  "Mean recorded score per module, hardest at the bottom. The league exists for moderation conversations: "
  + "BIO205 (71.4) versus BUS101 (79.8) is an 8-point spread, and the chart makes it visible without "
  + "ranking a whole department. The missing-scores caveat sits in the page footnote, because a module's "
  + "recorded average runs high when its low scores vanish.");
chart("clmodules_fC2", "Fail rate per module, watch line at 15%",
  "Every module's share of Fail results, orange above the watch line. In the curved world no module "
  + "clears the line — the chart stays in the catalogue and stays honest when empty; the table beside it carries the counts so nobody "
  + "reacts to a rate computed on a handful of students.");
chart("clmodule_fC3", "One module's score distribution",
  "The module's graded scores as a histogram. The low tail is partly MNAR — missing scores are mostly low "
  + "ones — so the shape reads optimistic, and the page says so.");
chart("clmodule_fC4", "One module's final results",
  "The module's outcome mix across all completed terms (Pass, Distinction, Fail, Withdrawn), as counts — "
  + "a module-level summary the college can compare against the campus mix of 97.6% pass-any.");
chart("cequity_fC5", "Pass-any rate by IMD band",
  "Pass-any per band (1 = most deprived). The pooled gap between bands 8–10 and 1–3 is 1.5 pp (98.3% vs "
  + "96.7% in the captured view), and the caption carries the effect size — Cramér's V 0.032, a real but "
  + "weak association. Both halves, always.");
chart("cequity_fC6", "Withdrawal rate by IMD band",
  "The other half of the equity story: withdrawal climbs from 1.2% in band 1 to 4.7% in band 10. "
  + "Deprivation shows up first as leaving, not failing — which changes what support should target.");
chart("ctrends_fC7", "Outcome mix per term",
  "Stacked Pass / Distinction / Fail / Withdrawn per term. The stability is the finding: 38.1/59.5/0.4/2.0 "
  + "holds across all completed terms, and the live term is partial by design.");
chart("ctrends_fC8", "Attendance per term",
  "Campus attendance per term: flat at 84.7–84.9%. An honest null — the chart stays in the catalogue so "
  + "the dashboard cannot accidentally invent a trend.");
chart("ctrends_fC9", "Engagement per term",
  "Mean clicks per platform record: ~10.5 in completed terms, slightly lower in the live snapshot (partial "
  + "at week 8).");
chart("ctrends_fC10", "When students quit",
  "Withdrawals by term week: an early wave from week 3 (83), a lull, then a rise to 104 in week 9 after "
  + "the midterm. The shape — not the total — is the message: two windows where retention support could "
  + "land.");

// ---------------- 7. limitations ----------------
children.push(h1("7.  Limitations"));
children.push(bullet("MNAR survivor bias. ", "15.7% of scores are missing and almost all of them are low; every "
  + "score average is ~3.2 points optimistic. Outcome rates are unaffected."));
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

// ---------------- assemble: front (cover/toc/index) + body ----------------
children.unshift(...buildFront());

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
fs.writeFileSync(path.join(HERE, "PHASE3-4_REPORT.docx"), buf);
console.log("PHASE3-4_REPORT.docx written:", buf.length, "bytes,", figN, "figures,", tabN, "tables");
