// make_deck.mjs — AMS 1910 project-discussion deck (15 slides), styled to the MyCampus dashboard:
// navy #0A1172 chrome, #F1F3F6 canvas, white cards, orange chip motif, site tables, Okabe-Ito charts.
// One message per slide; layouts vary: split-panel, flow, tables, emphasis-weighted cards, chart-dominant.
import pptxgen from "pptxgenjs";
import * as fs from "fs";
import * as path from "path";
import { fileURLToPath } from "url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LOGO = path.join(HERE, "edin_logo.png");
const OUT = path.join(HERE, "AMS1910_Project_Discussion.pptx");

// ---- site palette (dashboard/src/index.css + ui.tsx) ----
const NAVY = "0A1172", INK = "202124", MUTE = "5F6368", LINE = "DFE3E8",
  BG = "F1F3F6", CARD = "FFFFFF", ACCENT = "C8500A", DANGER_BG = "FDE8E6", DANGER = "B3261E",
  BLUE = "1B4FB8", ICE = "CADCFC", DIM = "6C7BC4";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Group 1";
pres.company = "EDiN Campus";

const THEME = {
  name: "MyCampus EDiN", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: INK, lt1: CARD, dk2: NAVY, lt2: BG, accent1: NAVY, accent2: BLUE,
    accent3: ACCENT, accent4: "009E73", accent5: MUTE, accent6: "9DB8DD", hlink: BLUE, folHlink: MUTE },
};
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.addSection({ title: "Opening" });

const FOOTER = "MyCampus · Education & Innovation Campus · AMS 1910 Group 1";

// ---------- helpers ----------
const card = (s, x, y, w, h, fill = CARD, line = LINE) => s.addShape(pres.ShapeType.roundRect, {
  x, y, w, h, rectRadius: 0.07, fill: { color: fill },
  line: { color: line, width: 1 },
  shadow: { type: "outer", color: "9AA4B0", blur: 5, offset: 1, angle: 90, opacity: 0.35 },
});
const chip = (s, x, y, label, size = 0.42) => {
  s.addShape(pres.ShapeType.roundRect, { x, y, w: size, h: size, rectRadius: 0.09, fill: { color: ACCENT } });
  s.addText(label, { x, y, w: size, h: size, align: "center", valign: "middle",
    fontFace: THEME.headFontFace, fontSize: 14, bold: true, color: CARD, margin: 0, isTextBox: true });
};
const t = (s, text, o) => s.addText(text, { fontFace: THEME.bodyFontFace, color: INK, isTextBox: true, margin: 0, ...o });
const title = (s, text) => t(s, text, { x: 0.55, y: 0.3, w: 12.23, h: 0.62,
  fontFace: THEME.headFontFace, fontSize: 27, bold: true, color: NAVY });

// site-style table: navy header row, thin rules, generous cells
const siteTable = (s, x, y, w, colW, header, rows, rowH, fontSize = 11) => {
  const data = [
    header.map(h => ({ text: h, options: { fill: { color: NAVY }, color: "FFFFFF", bold: true, fontSize: fontSize } })),
    ...rows.map(r => r.map(c => ({ text: c, options: { color: INK, fontSize } }))),
  ];
  s.addTable(data, { x, y, w, colW, rowH, fontFace: THEME.bodyFontFace,
    border: { type: "solid", color: LINE, pt: 0.75 }, fill: { color: CARD }, margin: [3, 8, 3, 8], valign: "middle" });
};

const logoCard = (s, x, y, w) => {
  const h = w / 1.764;
  card(s, x - 0.12, y - 0.12, w + 0.24, h + 0.24);
  s.addImage({ path: LOGO, x, y, w, h });
};

// section-progress pills (site pill style): 01 02 03, active one orange
const progress = (s, active) => {
  for (let i = 0; i < 3; i++) {
    const x = 0.55 + i * 0.78;
    s.addShape(pres.ShapeType.roundRect, { x, y: 6.42, w: 0.6, h: 0.22, rectRadius: 0.1,
      fill: { color: i + 1 === active ? ACCENT : NAVY }, line: { color: i + 1 === active ? ACCENT : "2A3AA0", width: 1 } });
  }
};

// ---------- layouts ----------
pres.defineSlideMaster({ title: "Dark", background: { color: NAVY },
  slideNumber: { x: 12.6, y: 7.05, color: DIM, fontFace: THEME.bodyFontFace, fontSize: 9 } });
pres.defineSlideMaster({ title: "Content", background: { color: BG },
  objects: [{ text: { text: FOOTER, options: { x: 0.55, y: 7.02, w: 9, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 9, color: MUTE, isTextBox: true, margin: 0 } } }],
  slideNumber: { x: 12.6, y: 7.05, color: MUTE, fontFace: THEME.bodyFontFace, fontSize: 9 } });

// =============== 1. TITLE + AGENDA ===============
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "Opening" });
  logoCard(s, 0.55, 0.45, 1.55);
  t(s, "MyCampus", { x: 0.55, y: 2.5, w: 7.4, h: 1.2, fontFace: THEME.headFontFace, fontSize: 64, bold: true, color: CARD });
  t(s, "A synthetic campus, provably cleaned, analyzed and dashboarded", {
    x: 0.55, y: 3.8, w: 7.3, h: 0.85, fontSize: 19, color: ICE });
  t(s, "Project discussion · Phase III + IV", { x: 0.55, y: 4.75, w: 7, h: 0.4, fontSize: 13, color: DIM });
  t(s, "Omar Afifi · Mohamed Sherif · Doaa Mostafa", { x: 0.55, y: 5.9, w: 7.3, h: 0.4, fontSize: 14, bold: true, color: CARD });
  t(s, "Education & Innovation Campus — seed \"MyCampus\" — December 2026", {
    x: 0.55, y: 6.35, w: 7.3, h: 0.35, fontSize: 11.5, color: DIM });
  // the three parts, as the site's landing role-card
  card(s, 8.3, 1.5, 4.48, 4.9);
  t(s, "Today, in three parts", { x: 8.62, y: 1.78, w: 3.9, h: 0.4, fontFace: THEME.headFontFace, fontSize: 15, bold: true, color: NAVY });
  const parts = [
    ["01", "Data generation & cleaning", "Omar Afifi", true],
    ["02", "Exploratory data analysis", "Mohamed Sherif", false],
    ["03", "Dashboard walkthrough", "Doaa Mostafa", false],
  ];
  parts.forEach((p, i) => {
    const y = 2.42 + i * 1.28;
    chip(s, 8.62, y, p[0], 0.4);
    t(s, p[1], { x: 9.18, y: y - 0.04, w: 3.4, h: 0.55, fontFace: THEME.headFontFace, fontSize: 13.5, bold: true, color: NAVY });
    t(s, p[2], { x: 9.18, y: y + 0.42, w: 2.4, h: 0.3, fontSize: 11, color: MUTE });
    if (p[3]) t(s, "presented today", { x: 11.35, y: y + 0.44, w: 1.3, h: 0.28, fontSize: 9.5, bold: true, color: ACCENT });
  });
  s.addNotes("Welcome. Three parts on one data spine: how we built and cleaned the data (Omar), what the analysis found (Sherif), the dashboard itself (Doaa). Everything regenerates from seed 'MyCampus'.");
}

// =============== 2. SECTION 01 DIVIDER ===============
pres.addSection({ title: "01 — Data generation & cleaning" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "01 — Data generation & cleaning" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "01", { x: 0.5, y: 2.35, w: 3.2, h: 1.6, fontFace: THEME.headFontFace, fontSize: 100, bold: true, color: ACCENT });
  t(s, "Data generation & cleaning", { x: 0.55, y: 4.15, w: 12, h: 0.85, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: CARD });
  t(s, "A campus built from a seed, a dozen problems planted on purpose, and a clean that has to prove itself", {
    x: 0.55, y: 5.15, w: 10.2, h: 0.75, fontSize: 16, color: ICE });
  t(s, "Omar Afifi", { x: 0.55, y: 6.0, w: 6, h: 0.4, fontSize: 13, bold: true, color: CARD });
  progress(s, 1);
  s.addNotes("Section 1: why we generate our own data, what we plant in it, how we clean it, and how we prove the clean worked.");
}

// =============== 3. WHY SYNTHETIC + WORLD GLANCE (split panel) ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  // navy half-panel, full-bleed left
  s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 4.35, h: 7.5, fill: { color: NAVY } });
  t(s, "Why we generate our own campus", { x: 0.55, y: 0.75, w: 3.5, h: 1.1, fontFace: THEME.headFontFace, fontSize: 21, bold: true, color: CARD });
  const why = [
    ["No real student data", "nothing personal is ever at stake"],
    ["One seed, one truth", "\"MyCampus\" — every number reproduces"],
    ["Realism is engineered", "ability × affinity, module difficulty ±6, the week-6 dip, engagement that pays"],
    ["Planted, provable flaws", "we hold the answer key, so every fix is measured — never guessed"],
  ];
  why.forEach((w, i) => {
    const y = 2.05 + i * 1.28;
    s.addShape(pres.ShapeType.roundRect, { x: 0.55, y: y + 0.06, w: 0.14, h: 0.14, rectRadius: 0.03, fill: { color: ACCENT } });
    t(s, w[0], { x: 0.85, y, w: 3.3, h: 0.35, fontFace: THEME.headFontFace, fontSize: 14, bold: true, color: CARD });
    t(s, w[1], { x: 0.85, y: y + 0.38, w: 3.3, h: 0.8, fontSize: 11.5, color: ICE });
  });
  // the world, as the site's tiles
  t(s, "The world at a glance", { x: 4.85, y: 0.55, w: 8, h: 0.5, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: NAVY });
  const tiles = [
    ["2,000", "students", "ability & background per student"],
    ["80", "instructors", "8 departments"],
    ["40", "modules", "ART to MTH"],
    ["5", "terms", "2024A → 2026A"],
    ["200", "offerings", "1,800 assessments"],
    ["40,000", "enrollments", "8,000 live this term"],
    ["809,032", "attendance", "present / late / absent"],
    ["332,882", "submissions", "every graded item"],
  ];
  tiles.forEach((tl, i) => {
    const x = 4.85 + (i % 4) * 2.01, y = i < 4 ? 1.25 : 2.95, w = 1.91, h = 1.55;
    card(s, x, y, w, h);
    t(s, tl[0], { x: x + 0.2, y: y + 0.12, w: w - 0.4, h: 0.5, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
    t(s, tl[1], { x: x + 0.2, y: y + 0.64, w: w - 0.4, h: 0.28, fontSize: 11, bold: true, color: ACCENT });
    t(s, tl[2], { x: x + 0.2, y: y + 0.94, w: w - 0.4, h: 0.55, fontSize: 9.5, color: MUTE });
  });
  card(s, 4.85, 4.72, 7.93, 0.95);
  t(s, "3.1M", { x: 5.15, y: 4.86, w: 1.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
  t(s, "platform-activity rows", { x: 5.15, y: 5.32, w: 1.9, h: 0.3, fontSize: 9.5, bold: true, color: ACCENT });
  t(s, "+ a 300-student wellbeing diary (117,600 day-records). The live term 2026A is frozen at week 8 — the dashboard's \"today\".", {
    x: 7.15, y: 4.86, w: 5.4, h: 0.75, fontSize: 11, color: INK, valign: "middle" });
  s.addNotes("Scale: 4.4M rows across 12 tables after cleaning. The behavioural relationships are planted deliberately — the EDA is meant to find them; if it doesn't, the generator is wrong.");
}

// =============== 4. PIPELINE ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "Four stages, three layers, one seed");
  const steps = [
    ["generate_data.py", "pristine world", "data/clean — the answer key, 12 tables, no flaws"],
    ["make_messy.py", "the damaged drop", "data/messy — every planted problem applied in place"],
    ["clean_data.py", "the provable clean", "data/cleaned — 11 deterministic stages, full log"],
    ["quality_checks.py", "the gates", "invariants + 5 checks; the build fails loudly"],
  ];
  steps.forEach((st, i) => {
    const x = 0.55 + i * 3.12, y = 1.5, w = 2.9, h = 2.6;
    card(s, x, y, w, h);
    chip(s, x + 0.25, y + 0.28, String(i + 1), 0.38);
    t(s, st[0], { x: x + 0.25, y: y + 0.82, w: w - 0.5, h: 0.4, fontFace: THEME.headFontFace, fontSize: 14, bold: true, color: NAVY });
    t(s, st[1], { x: x + 0.25, y: y + 1.22, w: w - 0.5, h: 0.34, fontSize: 11.5, bold: true, color: ACCENT });
    t(s, st[2], { x: x + 0.25, y: y + 1.58, w: w - 0.5, h: 0.95, fontSize: 10.5, color: MUTE });
    if (i < 3) t(s, "→", { x: x + w - 0.02, y: y + 1.0, w: 0.28, h: 0.5, fontSize: 18, bold: true, color: MUTE, align: "center" });
  });
  siteTable(s, 0.55, 4.5, 12.23, [2.6, 7.03, 2.6],
    ["Layer", "Role", "Shipped as"],
    [["data/clean", "pristine truth — used only to grade the clean", "12 × .csv.gz"],
     ["data/messy", "what a careless warehouse would hand us", "12 × .csv.gz"],
     ["data/cleaned", "the only layer the analysis and dashboard read", "12 × .csv.gz"]],
    0.5, 11.5);
  s.addNotes("Deterministic end to end. The pristine layer is quarantined — it appears exactly twice later: as the MNAR answer key and the missingness staircase.");
}

// =============== 5. WHAT WE PLANT ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "Every problem is planted at a known scale");
  siteTable(s, 0.55, 1.35, 12.23, [3.45, 2.75, 1.7, 4.33],
    ["Problem", "Planted in", "Scale", "The decision it forces"],
    [["Garbage tokens — \"n/a\", \"-\", \"NULL\"", "students, modules, activity", "≈7,060 cells", "nulled — never mistaken for a real value"],
     ["Impossible values", "GPA > 4 · stress 0 / 7 · score 999", "615 cells", "validated against known ranges, nulled"],
     ["Weights that don't sum to 100", "4 gradebooks at 92", "4 offerings", "rescaled to the promised 100"],
     ["Backdated hand-ins", "submitted before the due date", "40 rows", "dropped, count logged"],
     ["Orphan foreign keys", "attendance, submissions", "40 rows", "dropped — nothing points at ghosts"],
     ["Duplicate rows", "exact + conflicting rewrites", "14,396 rows", "merged by rule, conflicts first"],
     ["EU-format dates", "lectures, submissions", "6,741 values", "day>12 evidence, rewritten to ISO"],
     ["Sleep recorded in minutes", "device B", "941 rows", "÷60 — the unit evidence, not a hunch"],
     ["Systematic sensor error", "device A reads 0.70 h low", "72,246 rows", "offset estimated on matched days, removed"],
     ["Bot bursts + one contextual spike", "activity; ART230's reading week ~8×", "14 rows · 1 flag", "bursts removed; the spike kept, flagged"]],
    0.485, 10.5);
  s.addNotes("Ten defect families, each with a known size — so the cleaning report can state exactly how many cells it fixed. The ART230 spike is planted once and deliberately kept: spotting a course-wide pattern is a different skill from catching a bad cell.");
}

// =============== 6. MISSINGNESS BY DESIGN (emphasis-weighted) ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "Missingness, by design");
  // left: the two fillable mechanisms, smaller
  const small = [
    ["MCAR", "Pure chance — ≈1.5% of diary cells blank at random.", "Fill from the student's own ±5-day median window; hit rate measured against the truth."],
    ["MAR", "Follows a visible column — IMD band missing for ≈28% of commuting students.", "Fill with the most common band in the same region — keeps the equity analysis possible."],
  ];
  small.forEach((c, i) => {
    const y = 1.4 + i * 2.62;
    card(s, 0.55, y, 4.1, 2.45);
    s.addShape(pres.ShapeType.roundRect, { x: 0.85, y: y + 0.28, w: 1.1, h: 0.44, rectRadius: 0.09, fill: { color: NAVY } });
    t(s, c[0], { x: 0.85, y: y + 0.28, w: 1.1, h: 0.44, align: "center", valign: "middle", fontFace: THEME.headFontFace, fontSize: 13, bold: true, color: CARD });
    t(s, c[1], { x: 0.85, y: y + 0.88, w: 3.5, h: 0.85, fontSize: 11.5, bold: true, color: INK });
    t(s, c[2], { x: 0.85, y: y + 1.7, w: 3.5, h: 0.65, fontSize: 10.5, color: MUTE });
  });
  // right: MNAR, the big card — importance weighted by size
  card(s, 4.95, 1.4, 7.83, 5.07);
  s.addShape(pres.ShapeType.roundRect, { x: 5.3, y: 1.72, w: 1.35, h: 0.5, rectRadius: 0.1, fill: { color: ACCENT } });
  t(s, "MNAR", { x: 5.3, y: 1.72, w: 1.35, h: 0.5, align: "center", valign: "middle", fontFace: THEME.headFontFace, fontSize: 14, bold: true, color: CARD });
  t(s, "Missingness depends on the value itself", { x: 6.85, y: 1.78, w: 5.7, h: 0.45, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: NAVY });
  t(s, "15.7% of submission scores are missing — and almost all of them are low ones. Sub-40 true scores vanish 96% of the time; 80+ scores survive 99.4% of the time.", {
    x: 5.3, y: 2.45, w: 7.1, h: 0.95, fontSize: 13, color: INK });
  const rules = [
    ["52,113 of 52,247", "planted-missing scores left NULL — the rest died with dropped duplicate and orphan rows"],
    ["0 scores imputed", "any inserted value drags survivors toward the low tail and manufactures success"],
    ["+3.17 points", "the survivor bias in every recorded average — quantified against the pristine key, published, never hidden"],
  ];
  rules.forEach((r, i) => {
    const y = 3.55 + i * 0.95;
    t(s, r[0], { x: 5.3, y, w: 2.6, h: 0.5, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: i === 2 ? ACCENT : NAVY, valign: "middle" });
    t(s, r[1], { x: 8.0, y, w: 4.45, h: 0.85, fontSize: 10.5, color: MUTE, valign: "middle" });
  });
  s.addNotes("Three missingness mechanisms, three policies: fill, fill-with-care, never fill. The MNAR stance is the project's defining decision — everything downstream inherits it.");
}

// =============== 7. MNAR STAIRCASE (chart-dominant) ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "The MNAR staircase — what missingness did to our grades");
  card(s, 0.55, 1.4, 8.35, 5.15);
  t(s, "Share of true scores that go missing, by score band", { x: 0.9, y: 1.62, w: 7.6, h: 0.35, fontSize: 13.5, bold: true, color: INK });
  t(s, "Low scores vanish; high scores survive. That staircase is the fingerprint of MNAR.", {
    x: 0.9, y: 1.98, w: 7.6, h: 0.35, fontSize: 11.5, color: ACCENT, bold: true });
  s.addChart(pres.ChartType.bar, [{ name: "Missing %", labels: ["0–39", "40–59", "60–79", "80–100"], values: [95.9, 57.2, 10.1, 0.6] }], {
    x: 0.9, y: 2.45, w: 7.65, h: 3.85, barDir: "col", barGapWidthPct: 55,
    chartColors: [NAVY], showTitle: false, showLegend: false, showValue: true,
    dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0.0\"%\"",
    catAxisLabelColor: MUTE, catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12, catAxisLineColor: LINE,
    valAxisHidden: true, valAxisMaxVal: 100, valAxisMinVal: 0,
    valGridLine: { style: "none" }, catGridLine: { style: "none" },
  });
  const rail = [
    ["+3.17 pts", "how far recorded averages run above the pristine truth — survivor bias, measured, published"],
    ["never imputed", "outcome rates are untouched by the bias: who passed is honest, every level carries the caveat"],
    [" travels everywhere", "the EDA, the prediction model and every dashboard average inherit this number with the data"],
  ];
  rail.forEach((r, i) => {
    const y = 1.4 + i * 1.78;
    card(s, 9.2, y, 3.58, 1.6);
    t(s, r[0], { x: 9.5, y: y + 0.16, w: 3.0, h: 0.5, fontFace: THEME.headFontFace, fontSize: i === 0 ? 22 : 16, bold: true, color: i === 0 ? ACCENT : NAVY });
    t(s, r[1], { x: 9.5, y: y + 0.66, w: 3.0, h: 0.85, fontSize: 10.5, color: MUTE });
  });
  s.addNotes("Joining the cleaned layer to the pristine answer key measures exactly what missingness did. We publish the bias instead of imputing it away.");
}

// =============== 8. THE CLEAN: ELEVEN STAGES ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "The clean: eleven deterministic stages, one log");
  siteTable(s, 0.55, 1.35, 12.23, [2.35, 7.53, 2.35],
    ["Stage", "What it does", "Headline count"],
    [["S0 · Load", "empty cells stay empty — a sentinel keeps '' distinct from a real blank", "—"],
     ["S1 · Label chaos", "gender / region spelling variants re-coded to the canonical label", "120 cells"],
     ["S2 · Garbage cells", "placeholder tokens nulled; honest business blanks kept NULL", "7,060 tokens"],
     ["S3 · EU dates", "DD/MM rewrites detected by day>12 evidence, converted to ISO", "6,741 dates"],
     ["S4 · Validity", "impossible values nulled; four gradebooks rescaled to 100", "615 + 4"],
     ["S5 · Duplicates", "exact grain dupes and conflicting rewrites removed by rule", "14,396 rows"],
     ["S6 · Orphan FKs", "rows pointing at deleted lectures / assessments dropped", "40 rows"],
     ["S7 · Unit chaos", "sleep in minutes converted (÷60)", "922 values"],
     ["S8 · Systematic error", "device-A sleep offset estimated on matched days, removed", "72,246 rows"],
     ["S9 · Missing data", "MCAR window-median, MAR mode-by-region, MNAR left null", "52,113 left null"],
     ["S10 · Outliers", "bot bursts removed; the ART230 spike flagged, not deleted", "14 rows · 1 flag"]],
    0.455, 10.5);
  s.addNotes("Eleven stages, one log: every row the cleaner touches is counted and justified. Removal is the exception — 14,396 of 3.1M activity rows; the rest is cell-level repair.");
}

// =============== 9. THE LINE WE DON'T CROSS ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "The line we don't cross: scores are never filled");
  // quote, dominant
  card(s, 0.55, 1.4, 7.9, 2.75);
  t(s, "\u201CAny number we insert would be a guess — and because the missing scores are mostly low ones, the guess would make the whole course look better than it really is.\u201D",
    { x: 0.95, y: 1.72, w: 7.1, h: 1.75, fontSize: 19, italic: true, color: NAVY });
  t(s, "— cleaning report, stage S9", { x: 0.95, y: 3.62, w: 7.1, h: 0.35, fontSize: 11, color: MUTE });
  // what filling would have done (danger-tinted, the site's alert tone without the stripe)
  card(s, 0.55, 4.4, 7.9, 2.07, DANGER_BG, "F3C8C3");
  t(s, "What filling would have done", { x: 0.95, y: 4.6, w: 7.1, h: 0.4, fontFace: THEME.headFontFace, fontSize: 13.5, bold: true, color: DANGER });
  t(s, "Imputing the overall mean (~76) would drag every missing low score up — a campus with no struggling students at all, and no staircase left in any histogram. The equity analysis would inherit the invented marks.",
    { x: 0.95, y: 5.05, w: 7.1, h: 1.25, fontSize: 12, color: INK });
  // right rail: how the rule holds
  const rail = [
    ["Standings use graded weight only", "earned points ÷ graded weight — missing work never counts as zero, and never as a made-up mark"],
    ["Averages carry a published bias", "every mean is ~3.2 points optimistic; the caveat travels with the statistic"],
    ["Outcome rates stay honest", "who passed and who withdrew are unaffected — the bias moves levels, not rates"],
  ];
  rail.forEach((r, i) => {
    const y = 1.4 + i * 1.78;
    card(s, 8.75, y, 4.03, 1.6);
    t(s, r[0], { x: 9.05, y: y + 0.16, w: 3.45, h: 0.55, fontFace: THEME.headFontFace, fontSize: 13, bold: true, color: NAVY });
    t(s, r[1], { x: 9.05, y: y + 0.72, w: 3.45, h: 0.8, fontSize: 10.5, color: MUTE });
  });
  s.addNotes("The stance in one line: publish bias, never impute it away. Standings divide earned points by graded weight only, so a missing score is neither a zero nor a guess.");
}

// =============== 10. KEPT, PROVEN, HANDED OVER ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "What we keep, how we prove it, what ships");
  const tiles = [
    ["Kept on purpose", "The ART230 reading-week spike (~8× its normal clicks) stays, flagged — silently deleting a course's evidence is worse than a visible flag. So do 41 zero scores: a tail value is real data; 999 is the defect."],
    ["Proven, loudly", "5 / 5 quality checks pass on the cleaned layer; 40+ fail-loud invariants guard the generator; headers are frozen and verified on every write. The build refuses to ship quietly broken."],
    ["Shipped, all three layers", "data/clean, data/messy and data/cleaned — 12 gzipped tables each — plus a 2,364-file JSON layer that feeds the React dashboard. Anyone can diff messy against cleaned and audit every decision."],
    ["Honest nulls preserved", "Nobody ever submits late — all 280,714 graded hand-ins sit inside their window. The late group is empty and we report the null instead of manufacturing a difference."],
  ];
  tiles.forEach((tl, i) => {
    const x = 0.55 + (i % 2) * 6.22, y = i < 2 ? 1.4 : 3.5, w = 6.0, h = 1.95;
    card(s, x, y, w, h);
    t(s, tl[0], { x: x + 0.3, y: y + 0.18, w: w - 0.6, h: 0.4, fontFace: THEME.headFontFace, fontSize: 14.5, bold: true, color: NAVY });
    t(s, tl[1], { x: x + 0.3, y: y + 0.62, w: w - 0.6, h: 1.25, fontSize: 11, color: INK });
  });
  // the handoff strip
  card(s, 0.55, 5.65, 12.23, 1.05);
  t(s, "Handoff", { x: 0.9, y: 5.82, w: 1.5, h: 0.7, fontFace: THEME.headFontFace, fontSize: 15, bold: true, color: ACCENT, valign: "middle" });
  t(s, [
    { text: "75.7%", options: { bold: true, color: NAVY, fontSize: 14 } },
    { text: " observed mean (+3.17 MNAR caveat)   ·   ", options: { color: INK, fontSize: 12 } },
    { text: "15.7%", options: { bold: true, color: NAVY, fontSize: 14 } },
    { text: " of scores missing   ·   live term frozen at ", options: { color: INK, fontSize: 12 } },
    { text: "week 8", options: { bold: true, color: NAVY, fontSize: 14 } },
    { text: "   ·   rule for the next two parts: ", options: { color: INK, fontSize: 12 } },
    { text: "never impute, always quantify", options: { bold: true, color: ACCENT, fontSize: 12 } },
  ], { x: 2.5, y: 5.82, w: 9.9, h: 0.7, valign: "middle" });
  s.addNotes("Close the section with the four facts the analysis inherits — then hand over to Sherif.");
}

// =============== 11. SECTION 02 DIVIDER + FRAME ===============
pres.addSection({ title: "02 — Exploratory data analysis" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "02 — Exploratory data analysis" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "02", { x: 0.5, y: 2.35, w: 3.2, h: 1.6, fontFace: THEME.headFontFace, fontSize: 100, bold: true, color: ACCENT });
  t(s, "Exploratory data analysis", { x: 0.55, y: 4.15, w: 12, h: 0.85, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: CARD });
  t(s, "Distributions, behaviour and outcomes, equity, temporal shape, and prediction", {
    x: 0.55, y: 5.15, w: 10.2, h: 0.5, fontSize: 16, color: ICE });
  t(s, "Mohamed Sherif", { x: 0.55, y: 5.85, w: 6, h: 0.4, fontSize: 13, bold: true, color: CARD });
  progress(s, 2);
  s.addNotes("Sherif's section starts here.");
}
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "02 — Exploratory data analysis" });
  t(s, "Exploratory data analysis — Mohamed Sherif", { x: 0.55, y: 0.3, w: 12.23, h: 0.55, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
  t(s, "Slides for this section go here.", { x: 0.55, y: 3.4, w: 12.23, h: 0.5, align: "center", fontSize: 15, color: MUTE });
  s.addNotes("Reserved for Mohamed Sherif's EDA slides.");
}

// =============== 13. SECTION 03 DIVIDER + FRAME ===============
pres.addSection({ title: "03 — Dashboard walkthrough" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "03 — Dashboard walkthrough" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "03", { x: 0.5, y: 2.35, w: 3.2, h: 1.6, fontFace: THEME.headFontFace, fontSize: 100, bold: true, color: ACCENT });
  t(s, "Dashboard walkthrough", { x: 0.55, y: 4.15, w: 12, h: 0.85, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: CARD });
  t(s, "Three personas — student, instructor, college — reading the same cleaned data", {
    x: 0.55, y: 5.15, w: 10.2, h: 0.5, fontSize: 16, color: ICE });
  t(s, "Doaa Mostafa", { x: 0.55, y: 5.85, w: 6, h: 0.4, fontSize: 13, bold: true, color: CARD });
  progress(s, 3);
  s.addNotes("Doaa's section starts here.");
}
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "03 — Dashboard walkthrough" });
  t(s, "Dashboard walkthrough — Doaa Mostafa", { x: 0.55, y: 0.3, w: 12.23, h: 0.55, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
  t(s, "Slides for this section go here.", { x: 0.55, y: 3.4, w: 12.23, h: 0.5, align: "center", fontSize: 15, color: MUTE });
  s.addNotes("Reserved for Doaa Mostafa's dashboard slides.");
}

// =============== 14. CLOSING ===============
pres.addSection({ title: "Closing" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "Closing" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "Thank you", { x: 0.55, y: 2.7, w: 12, h: 1.05, fontFace: THEME.headFontFace, fontSize: 54, bold: true, color: CARD });
  t(s, "Questions — and the dashboard is live, if you'd rather poke it than ask.", { x: 0.55, y: 3.9, w: 11, h: 0.5, fontSize: 17, color: ICE });
  t(s, "github.com/Omar-Afifi-Salama/MyCampus", { x: 0.55, y: 4.65, w: 11, h: 0.4, fontSize: 14, bold: true, color: CARD });
  t(s, "Omar Afifi · Mohamed Sherif · Doaa Mostafa — AMS 1910, Education & Innovation Campus", {
    x: 0.55, y: 5.2, w: 11, h: 0.4, fontSize: 12, color: DIM });
  s.addNotes("Close. Point people to the repo and the live dashboard.");
}

await pres.writeFile({ fileName: OUT });
console.log("written:", OUT, fs.statSync(OUT).size, "bytes");
