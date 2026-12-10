// make_deck.mjs — AMS 1910 project-discussion deck (15 slides), MyCampus dashboard design system.
// Simplified: no small annotation text, minimum body size 11pt, short lines.
// Copy passes the humanizer rules (blader/humanizer): no em dashes, no not-X-but-Y, no triads.
import pptxgen from "pptxgenjs";
import * as fs from "fs";
import * as path from "path";
import { fileURLToPath } from "url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LOGO = path.join(HERE, "edin_logo.png");
const SHOT_COLLEGE = "/home/omar/Coding/real-projects/data-science-project/phase4/screenshots/deck_college_home.png"; // 1440x1024
const SHOT_ROSTER = "/home/omar/Coding/real-projects/data-science-project/phase4/screenshots/react_icourse_students.png"; // 1280x900
const OUT = path.join(HERE, "AMS1910_Project_Discussion.pptx");

// ---- site palette (dashboard/src/index.css + ui.tsx) ----
const NAVY = "0A1172", GHOST = "1E2B8A", INK = "202124", MUTE = "5F6368", LINE = "DFE3E8",
  BG = "F1F3F6", CARD = "FFFFFF", ACCENT = "C8500A", ORANGE = "D55E00",
  DANGER_BG = "FDE8E6", DANGER = "B3261E", BLUE = "1B4FB8", ICE = "CADCFC", DIM = "6C7BC4";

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

const FOOTER = "MyCampus · AMS 1910 Group 1";

// ---------- helpers ----------
const card = (s, x, y, w, h, fill = CARD, line = LINE) => s.addShape(pres.ShapeType.roundRect, {
  x, y, w, h, rectRadius: 0.06, fill: { color: fill },
  line: { color: line, width: 0.75 },
  shadow: { type: "outer", color: "8A94A5", blur: 4, offset: 1, angle: 90, opacity: 0.22 },
});
const chip = (s, x, y, label, size = 0.4) => {
  s.addShape(pres.ShapeType.roundRect, { x, y, w: size, h: size, rectRadius: 0.08, fill: { color: ACCENT } });
  s.addText(label, { x, y, w: size, h: size, align: "center", valign: "middle",
    fontFace: THEME.headFontFace, fontSize: 13, bold: true, color: CARD, margin: 0, isTextBox: true });
};
const t = (s, text, o) => s.addText(text, { fontFace: THEME.bodyFontFace, color: INK, isTextBox: true, margin: 0, ...o });
const title = (s, text) => t(s, text, { x: 0.55, y: 0.26, w: 11.2, h: 0.66,
  fontFace: THEME.headFontFace, fontSize: 29, bold: true, color: NAVY });
const brand = (s) => s.addImage({ path: LOGO, x: 12.25, y: 0.34, w: 0.53, h: 0.53 * 1124 / 1983 });

const browserFrame = (s, x, y, w, imgPath, imgW, imgH) => {
  const bar = 0.3;
  const h = bar + w * imgH / imgW;
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.06, fill: { color: CARD },
    line: { color: "3A47A8", width: 1.5 },
    shadow: { type: "outer", color: "04081F", blur: 9, offset: 3, angle: 90, opacity: 0.4 } });
  s.addShape(pres.ShapeType.rect, { x, y, w, h: bar, fill: { color: NAVY } });
  ["E5574E", "F5BE4F", "57C154"].forEach((c, i) => s.addShape(pres.ShapeType.ellipse, {
    x: x + 0.14 + i * 0.17, y: y + bar / 2 - 0.04, w: 0.08, h: 0.08, fill: { color: c } }));
  s.addImage({ path: imgPath, x, y: y + bar, w, h: h - bar });
  return h;
};

const siteTable = (s, x, y, w, colW, header, rows, rowH, fontSize = 12, boldCols = []) => {
  const data = [
    header.map(h => ({ text: h, options: { fill: { color: NAVY }, color: "FFFFFF", bold: true, fontSize } })),
    ...rows.map(r => r.map((c, ci) => ({ text: c, options: boldCols.includes(ci)
      ? { color: NAVY, bold: true, fontSize } : { color: INK, fontSize } }))),
  ];
  s.addTable(data, { x, y, w, colW, rowH, fontFace: THEME.bodyFontFace,
    border: { type: "solid", color: LINE, pt: 0.75 }, fill: { color: CARD }, margin: [4, 10, 4, 10], valign: "middle" });
};

const logoCard = (s, x, y, w) => {
  const h = w / 1.764;
  card(s, x - 0.1, y - 0.1, w + 0.2, h + 0.2);
  s.addImage({ path: LOGO, x, y, w, h });
};

const marker = (s, x, y) => s.addShape(pres.ShapeType.roundRect, {
  x, y, w: 0.13, h: 0.13, rectRadius: 0.03, fill: { color: ACCENT } });

const progress = (s, active) => {
  for (let i = 0; i < 3; i++) {
    const x = 0.55 + i * 0.78;
    s.addShape(pres.ShapeType.roundRect, { x, y: 6.48, w: 0.6, h: 0.2, rectRadius: 0.1,
      fill: { color: i + 1 === active ? ACCENT : NAVY }, line: { color: i + 1 === active ? ACCENT : "2A3AA0", width: 1 } });
  }
};

const insideCard = (s, items) => {
  card(s, 7.95, 2.5, 4.83, 3.3);
  t(s, "Inside this part", { x: 8.35, y: 2.78, w: 4.1, h: 0.4, fontFace: THEME.headFontFace, fontSize: 16, bold: true, color: NAVY });
  items.forEach((it, i) => {
    const y = 3.42 + i * 0.58;
    marker(s, 8.35, y + 0.06);
    t(s, it, { x: 8.64, y: y - 0.05, w: 3.9, h: 0.45, fontSize: 13, color: INK, valign: "middle" });
  });
};

// ---------- layouts ----------
pres.defineSlideMaster({ title: "Dark", background: { color: NAVY },
  objects: [{ text: { text: FOOTER, options: { x: 0.55, y: 7.05, w: 9, h: 0.28, fontFace: THEME.bodyFontFace, fontSize: 9.5, color: DIM, isTextBox: true, margin: 0 } } }],
  slideNumber: { x: 12.6, y: 7.05, color: DIM, fontFace: THEME.bodyFontFace, fontSize: 9.5 } });
pres.defineSlideMaster({ title: "Content", background: { color: BG },
  objects: [{ text: { text: FOOTER, options: { x: 0.55, y: 7.02, w: 9, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 9.5, color: MUTE, isTextBox: true, margin: 0 } } }],
  slideNumber: { x: 12.6, y: 7.05, color: MUTE, fontFace: THEME.bodyFontFace, fontSize: 9.5 } });

// =============== 1. TITLE ===============
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "Opening" });
  logoCard(s, 0.55, 0.4, 1.3);
  browserFrame(s, 7.65, 0.95, 5.2, SHOT_COLLEGE, 1440, 1024);
  t(s, "MyCampus", { x: 0.55, y: 1.7, w: 7, h: 1.1, fontFace: THEME.headFontFace, fontSize: 60, bold: true, color: CARD });
  t(s, "A synthetic campus, provably cleaned, analyzed and dashboarded", {
    x: 0.55, y: 2.9, w: 6.8, h: 0.8, fontSize: 18, color: ICE });
  t(s, "Project discussion · Phase III + IV · December 2026", { x: 0.55, y: 3.85, w: 6.8, h: 0.38, fontSize: 13, color: DIM });
  const parts = [
    ["01", "Data generation & cleaning", "Omar Afifi"],
    ["02", "Exploratory data analysis", "Mohamed Sherif"],
    ["03", "Dashboard walkthrough", "Doaa Mostafa"],
  ];
  parts.forEach((p, i) => {
    const x = 0.55 + i * 4.35;
    t(s, p[0], { x, y: 5.55, w: 0.75, h: 0.5, fontFace: THEME.headFontFace, fontSize: 24, bold: true, color: ACCENT });
    t(s, p[1], { x: x + 0.72, y: 5.52, w: 3.4, h: 0.42, fontFace: THEME.headFontFace, fontSize: 13.5, bold: true, color: CARD });
    t(s, p[2], { x: x + 0.72, y: 5.94, w: 3.4, h: 0.3, fontSize: 11.5, color: ICE });
    if (i === 0) {
      s.addShape(pres.ShapeType.roundRect, { x: x + 2.0, y: 5.95, w: 1.25, h: 0.28, rectRadius: 0.13, fill: { color: ACCENT } });
      t(s, "today", { x: x + 2.0, y: 5.95, w: 1.25, h: 0.28, align: "center", valign: "middle", fontSize: 10.5, bold: true, color: CARD });
    }
  });
  t(s, "Education & Innovation Campus · seed \"MyCampus\"", { x: 0.55, y: 6.5, w: 7, h: 0.32, fontSize: 11.5, color: DIM });
  s.addNotes("Welcome. Three parts on one data spine: how we built and cleaned the data, what the analysis found, and the dashboard itself. Everything regenerates from seed MyCampus. The screenshot on the right is the live product.");
}

// =============== 2. SECTION 01 DIVIDER ===============
pres.addSection({ title: "01 — Data generation & cleaning" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "01 — Data generation & cleaning" });
  logoCard(s, 0.55, 0.4, 1.15);
  t(s, "01", { x: 8.3, y: 0.1, w: 5.0, h: 2.6, fontFace: THEME.headFontFace, fontSize: 210, bold: true, color: GHOST, align: "right" });
  t(s, "Data generation & cleaning", { x: 0.55, y: 2.75, w: 7.2, h: 1.5, fontFace: THEME.headFontFace, fontSize: 44, bold: true, color: CARD });
  t(s, "We built the campus from a seed, planted every problem on purpose, and counted every fix.", {
    x: 0.55, y: 4.35, w: 6.9, h: 0.85, fontSize: 15.5, color: ICE });
  t(s, "Omar Afifi", { x: 0.55, y: 5.45, w: 6, h: 0.4, fontSize: 13, bold: true, color: CARD });
  progress(s, 1);
  insideCard(s, ["A world from a seed", "Ten planted defect families", "The MNAR stance", "Eleven logged stages"]);
  s.addNotes("Section 1: why we generate our own data, what we plant in it, how we clean it, and how we prove the clean worked.");
}

// =============== 3. WHY SYNTHETIC + WORLD GLANCE ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  s.addShape(pres.ShapeType.rect, { x: 0, y: 0, w: 4.35, h: 7.5, fill: { color: NAVY } });
  brand(s);
  t(s, "Why we generate our own campus", { x: 0.55, y: 0.7, w: 3.5, h: 1.05, fontFace: THEME.headFontFace, fontSize: 21, bold: true, color: CARD });
  const why = [
    ["No real student data", "no person's data is at stake"],
    ["One seed: MyCampus", "every run regenerates the same world"],
    ["Realism is engineered", "ability, difficulty, deadline weeks, engagement"],
    ["Planted, provable flaws", "we hold the answer key, so fixes are measured"],
  ];
  why.forEach((w, i) => {
    const y = 1.95 + i * 1.24;
    marker(s, 0.55, y + 0.06);
    t(s, w[0], { x: 0.82, y, w: 3.35, h: 0.32, fontFace: THEME.headFontFace, fontSize: 14.5, bold: true, color: CARD });
    t(s, w[1], { x: 0.82, y: y + 0.36, w: 3.35, h: 0.75, fontSize: 12, color: ICE });
  });
  t(s, "The world at a glance", { x: 4.85, y: 0.52, w: 8, h: 0.48, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: NAVY });
  const tiles = [
    ["2,000", "students"], ["80", "instructors"], ["40", "modules"], ["5", "terms"],
    ["200", "offerings"], ["40,000", "enrollments"], ["809k", "attendance rows"], ["333k", "submissions"],
  ];
  tiles.forEach((tl, i) => {
    const x = 4.85 + (i % 4) * 2.01, y = i < 4 ? 1.2 : 3.0, w = 1.91, h = 1.65;
    card(s, x, y, w, h);
    t(s, tl[0], { x: x + 0.16, y: y + 0.22, w: w - 0.32, h: 0.55, fontFace: THEME.headFontFace, fontSize: 25, bold: true, color: NAVY });
    t(s, tl[1], { x: x + 0.16, y: y + 0.88, w: w - 0.32, h: 0.35, fontSize: 12, bold: true, color: ACCENT });
  });
  t(s, [
    { text: "3.1M", options: { bold: true, color: NAVY, fontSize: 16 } },
    { text: " activity rows  ·  ", options: { color: INK, fontSize: 13 } },
    { text: "117,600", options: { bold: true, color: NAVY, fontSize: 16 } },
    { text: " wellbeing records  ·  live term frozen at week 8", options: { color: INK, fontSize: 13 } },
  ], { x: 4.85, y: 5.05, w: 7.93, h: 0.5, valign: "middle" });
  s.addNotes("Scale: 4.4M rows across 12 tables after cleaning. The behavioural relationships are planted deliberately: the analysis is meant to find them, and if it doesn't, the generator is wrong. The live term 2026A is frozen at week 8, which is the dashboard's today.");
}

// =============== 4. PIPELINE ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "Four stages, three layers, one seed");
  brand(s);
  const steps = [
    ["generate_data.py", "pristine world", "the answer key, 12 tables, no flaws"],
    ["make_messy.py", "the damaged drop", "every planted problem applied in place"],
    ["clean_data.py", "the provable clean", "11 deterministic stages, full log"],
    ["quality_checks.py", "the gates", "5 checks; the build fails loudly"],
  ];
  steps.forEach((st, i) => {
    const x = 0.55 + i * 3.12, y = 1.45, w = 2.9, h = 2.3;
    card(s, x, y, w, h);
    chip(s, x + 0.22, y + 0.24, String(i + 1), 0.36);
    t(s, st[0], { x: x + 0.22, y: y + 0.74, w: w - 0.44, h: 0.38, fontFace: THEME.headFontFace, fontSize: 13.5, bold: true, color: NAVY });
    t(s, st[1], { x: x + 0.22, y: y + 1.12, w: w - 0.44, h: 0.32, fontSize: 12, bold: true, color: ACCENT });
    t(s, st[2], { x: x + 0.22, y: y + 1.46, w: w - 0.44, h: 0.75, fontSize: 11.5, color: MUTE });
    if (i < 3) t(s, "→", { x: x + w - 0.03, y: y + 0.85, w: 0.28, h: 0.5, fontSize: 22, bold: true, color: ACCENT, align: "center" });
  });
  siteTable(s, 0.55, 4.2, 12.23, [2.6, 7.03, 2.6],
    ["Layer", "Role", "Shipped as"],
    [["data/clean", "pristine truth, used only to grade the clean", "12 × .csv.gz"],
     ["data/messy", "what a careless warehouse would hand us", "12 × .csv.gz"],
     ["data/cleaned", "the only layer the analysis and dashboard read", "12 × .csv.gz"]],
    0.55, 12, [], [0]);
  s.addNotes("Deterministic end to end. The pristine layer appears exactly twice later: as the MNAR answer key and the missingness staircase.");
}

// =============== 5. WHAT WE PLANT ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "Every problem is planted at a known scale");
  brand(s);
  siteTable(s, 0.55, 1.35, 12.23, [4.6, 4.53, 3.1],
    ["Problem", "Planted in", "Scale"],
    [["Garbage tokens: \"n/a\", \"-\", \"NULL\"", "students, modules, activity", "≈7,060 cells"],
     ["Impossible values", "GPA > 4 · stress 0 / 7 · score 999", "615 cells"],
     ["Weights that don't sum to 100", "4 gradebooks at 92", "4 offerings"],
     ["Backdated hand-ins", "submitted before the due date", "40 rows"],
     ["Orphan foreign keys", "attendance, submissions", "40 rows"],
     ["Duplicate rows", "exact plus conflicting rewrites", "14,396 rows"],
     ["EU-format dates", "lectures, submissions", "6,741 values"],
     ["Sleep recorded in minutes", "device B", "941 rows"],
     ["Systematic sensor error", "device A reads 0.70 h low", "72,246 rows"],
     ["Bot bursts and one course-wide spike", "activity; ART230's reading week ~8×", "14 rows, 1 flag"]],
    0.485, 12, [2]);
  s.addNotes("Ten defect families, each with a known size, so the cleaning report can state exactly how many cells it fixed. The ART230 spike is planted once and deliberately kept: spotting a course-wide pattern is a different skill from catching a bad cell.");
}

// =============== 6. MISSINGNESS BY DESIGN ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "Missingness, by design");
  brand(s);
  const small = [
    ["MCAR", "1.5% of diary cells blank at random.", "Policy: fill from the same student's ±5-day median."],
    ["MAR", "IMD band missing for 28% of commuting students.", "Policy: fill with the most common band in the region."],
  ];
  small.forEach((c, i) => {
    const y = 1.35 + i * 2.55;
    card(s, 0.55, y, 4.1, 2.35);
    s.addShape(pres.ShapeType.roundRect, { x: 0.85, y: y + 0.28, w: 1.1, h: 0.44, rectRadius: 0.09, fill: { color: NAVY } });
    t(s, c[0], { x: 0.85, y: y + 0.28, w: 1.1, h: 0.44, align: "center", valign: "middle", fontFace: THEME.headFontFace, fontSize: 13, bold: true, color: CARD });
    t(s, c[1], { x: 0.85, y: y + 0.9, w: 3.5, h: 0.75, fontSize: 12.5, bold: true, color: INK });
    t(s, c[2], { x: 0.85, y: y + 1.7, w: 3.5, h: 0.55, fontSize: 12, color: INK });
  });
  card(s, 4.95, 1.35, 7.83, 4.9);
  s.addShape(pres.ShapeType.roundRect, { x: 5.3, y: 1.68, w: 1.35, h: 0.48, rectRadius: 0.1, fill: { color: ACCENT } });
  t(s, "MNAR", { x: 5.3, y: 1.68, w: 1.35, h: 0.48, align: "center", valign: "middle", fontFace: THEME.headFontFace, fontSize: 14, bold: true, color: CARD });
  t(s, "Missingness depends on the value itself", { x: 6.85, y: 1.73, w: 5.7, h: 0.42, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: NAVY });
  t(s, "15.7% of submission scores are missing, and almost all of them are low. Sub-40 scores vanish 96% of the time; 80+ scores survive 99.4% of the time.", {
    x: 5.3, y: 2.4, w: 7.1, h: 0.9, fontSize: 13.5, color: INK });
  const rules = [
    ["52,113 of 52,247", "planted-missing scores left NULL"],
    ["0", "scores imputed. A fill would invent passes that never happened"],
    ["+3.17 pts", "the bias in every recorded average, measured against the answer key"],
  ];
  rules.forEach((r, i) => {
    const y = 3.55 + i * 0.92;
    t(s, r[0], { x: 5.3, y, w: 2.65, h: 0.55, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: i === 2 ? ACCENT : NAVY, valign: "middle" });
    t(s, r[1], { x: 8.05, y, w: 4.4, h: 0.82, fontSize: 12, color: INK, valign: "middle" });
  });
  s.addNotes("Three missingness mechanisms, three policies: fill, fill with care, never fill. The MNAR stance is the project's defining decision, and everything downstream inherits it.");
}

// =============== 7. MNAR STAIRCASE ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "The MNAR staircase");
  brand(s);
  card(s, 0.55, 1.3, 12.23, 3.95);
  t(s, "Share of true scores that go missing, by score band", { x: 0.9, y: 1.5, w: 11.5, h: 0.35, fontSize: 13.5, bold: true, color: INK });
  t(s, "Low scores vanish; high scores survive.", {
    x: 0.9, y: 1.86, w: 11.5, h: 0.32, fontSize: 12, color: ACCENT, bold: true });
  s.addChart(pres.ChartType.bar, [{ name: "Missing %", labels: ["0–39", "40–59", "60–79", "80–100"], values: [95.9, 57.2, 10.1, 0.6] }], {
    x: 0.9, y: 2.25, w: 11.5, h: 2.85, barDir: "col", barGapWidthPct: 78,
    chartColors: [ORANGE, NAVY, NAVY, NAVY], showTitle: false, showLegend: false, showValue: true,
    dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0.0\"%\"",
    catAxisLabelColor: MUTE, catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12, catAxisLineColor: LINE,
    valAxisHidden: true, valAxisMaxVal: 100, valAxisMinVal: 0,
    valGridLine: { style: "none" }, catGridLine: { style: "none" },
  });
  const stats = [
    ["+3.17 pts", "recorded averages run above the true mean"],
    ["0 imputed", "outcome rates stay honest"],
    ["In every average", "the analysis and the dashboard inherit the caveat"],
  ];
  stats.forEach((r, i) => {
    const x = 0.55 + i * 4.18;
    card(s, x, 5.5, 3.94, 1.25);
    t(s, r[0], { x: x + 0.3, y: 5.64, w: 3.35, h: 0.5, fontFace: THEME.headFontFace, fontSize: 20, bold: true, color: i === 0 ? ACCENT : NAVY });
    t(s, r[1], { x: x + 0.3, y: 6.16, w: 3.35, h: 0.52, fontSize: 12, color: INK });
  });
  s.addNotes("Joining the cleaned layer to the pristine answer key measures exactly what missingness did. We publish the bias instead of imputing it away.");
}

// =============== 8. THE CLEAN: ELEVEN STAGES ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "The clean: eleven stages, one log");
  brand(s);
  siteTable(s, 0.55, 1.35, 12.23, [2.6, 7.03, 2.6],
    ["Stage", "What it does", "Count"],
    [["S0 · Load", "empty cells stay empty, kept apart from real blanks", "none"],
     ["S1 · Label chaos", "spelling variants re-coded to one label", "120 cells"],
     ["S2 · Garbage cells", "placeholder tokens nulled, honest blanks kept", "7,060 tokens"],
     ["S3 · EU dates", "DD/MM dates detected and rewritten to ISO", "6,741 dates"],
     ["S4 · Validity", "impossible values nulled, gradebooks rescaled to 100", "615 + 4"],
     ["S5 · Duplicates", "duplicate and conflicting rows removed", "14,396 rows"],
     ["S6 · Orphan FKs", "rows pointing at deleted records dropped", "40 rows"],
     ["S7 · Unit chaos", "sleep in minutes converted to hours", "922 values"],
     ["S8 · Systematic error", "device-A sleep offset estimated, then removed", "72,246 rows"],
     ["S9 · Missing data", "MCAR and MAR filled, MNAR left null", "52,113 left null"],
     ["S10 · Outliers", "bot bursts removed, the ART230 spike kept and flagged", "14 rows, 1 flag"]],
    0.455, 11.5, [2]);
  s.addNotes("Eleven stages, one log: every row the cleaner touches is counted and justified. Removal is the exception: 14,396 of 3.1M activity rows. The rest is cell-level repair.");
}

// =============== 9. THE LINE WE DON'T CROSS ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "Scores are never filled");
  brand(s);
  card(s, 0.55, 1.35, 7.9, 2.5);
  t(s, "\u201CAny number we insert would be a guess, and because the missing scores are mostly low ones, the guess would make the whole course look better than it really is.\u201D",
    { x: 0.95, y: 1.62, w: 7.1, h: 1.65, fontSize: 19, italic: true, color: NAVY });
  t(s, "Cleaning report, stage S9", { x: 0.95, y: 3.42, w: 7.1, h: 0.32, fontSize: 11.5, color: MUTE });
  card(s, 0.55, 4.05, 7.9, 2.0, DANGER_BG, "F3C8C3");
  t(s, "What filling would have done", { x: 0.95, y: 4.25, w: 7.1, h: 0.38, fontFace: THEME.headFontFace, fontSize: 13.5, bold: true, color: DANGER });
  t(s, "Imputing the overall mean would drag every missing low score up to about 76. The campus would look like it has no struggling students, and no staircase would be left in any histogram.",
    { x: 0.95, y: 4.68, w: 7.1, h: 1.2, fontSize: 12.5, color: INK });
  const rail = [
    ["Standings use graded weight only", "missing work never counts as zero"],
    ["Averages carry a known bias", "about 3.2 points high, stated with the number"],
    ["Outcome rates stay honest", "who passed is unaffected; averages are not"],
  ];
  rail.forEach((r, i) => {
    const y = 1.35 + i * 1.62;
    card(s, 8.75, y, 4.03, 1.45);
    t(s, r[0], { x: 9.05, y: y + 0.14, w: 3.45, h: 0.52, fontFace: THEME.headFontFace, fontSize: 13, bold: true, color: NAVY });
    t(s, r[1], { x: 9.05, y: y + 0.68, w: 3.45, h: 0.65, fontSize: 11.5, color: INK });
  });
  s.addNotes("The stance in one line: publish the bias, never impute it away. Standings divide earned points by graded weight only, so a missing score is neither a zero nor a guess.");
}

// =============== 10. KEPT, PROVEN, HANDED OVER ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  title(s, "What we keep, how we prove it, what ships");
  brand(s);
  card(s, 0.55, 1.35, 4.1, 5.2);
  t(s, "5 / 5", { x: 0.85, y: 1.58, w: 3.5, h: 0.9, fontFace: THEME.headFontFace, fontSize: 52, bold: true, color: ACCENT });
  t(s, "quality checks pass on the cleaned layer", { x: 0.85, y: 2.52, w: 3.5, h: 0.42, fontSize: 12.5, bold: true, color: INK });
  const proofs = [
    ["40+", "invariants guard the generator"],
    ["Frozen", "headers verified on every write"],
    ["3 layers", "shipped, 12 gzipped tables each"],
    ["2,364", "JSON files feed the dashboard"],
  ];
  proofs.forEach((p, i) => {
    const y = 3.2 + i * 0.82;
    t(s, p[0], { x: 0.85, y, w: 1.05, h: 0.58, fontFace: THEME.headFontFace, fontSize: 16, bold: true, color: NAVY, valign: "middle" });
    t(s, p[1], { x: 1.95, y, w: 2.55, h: 0.7, fontSize: 11.5, color: INK, valign: "middle" });
  });
  const kept = [
    ["Kept on purpose: the ART230 anomaly", "A course's reading week runs 8 times its normal clicks. Every day in it is plausible; the pattern is the anomaly. It stays, flagged. So do 41 zero scores: a tail value is real data, 999 is the defect."],
    ["Honest nulls preserved", "Nobody ever submits late. All 280,714 graded hand-ins sit inside their due window. The late group is empty, and we report that instead of inventing a difference."],
  ];
  kept.forEach((k, i) => {
    const y = 1.35 + i * 2.0;
    card(s, 4.95, y, 7.83, 1.83);
    t(s, k[0], { x: 5.3, y: y + 0.14, w: 7.1, h: 0.38, fontFace: THEME.headFontFace, fontSize: 14, bold: true, color: NAVY });
    t(s, k[1], { x: 5.3, y: y + 0.56, w: 7.1, h: 1.18, fontSize: 11.5, color: INK });
  });
  card(s, 4.95, 5.38, 7.83, 1.17);
  t(s, "Handoff", { x: 5.3, y: 5.55, w: 1.5, h: 0.82, fontFace: THEME.headFontFace, fontSize: 15, bold: true, color: ACCENT, valign: "middle" });
  t(s, [
    { text: "75.7%", options: { bold: true, color: NAVY, fontSize: 14 } },
    { text: " observed mean  ·  ", options: { color: INK, fontSize: 12 } },
    { text: "15.7%", options: { bold: true, color: NAVY, fontSize: 14 } },
    { text: " missing  ·  frozen at ", options: { color: INK, fontSize: 12 } },
    { text: "week 8", options: { bold: true, color: NAVY, fontSize: 14 } },
    { text: "  ·  next two parts: ", options: { color: INK, fontSize: 12 } },
    { text: "never impute, always quantify", options: { bold: true, color: ACCENT, fontSize: 12 } },
  ], { x: 6.7, y: 5.5, w: 5.9, h: 0.92, valign: "middle" });
  s.addNotes("Close the section with the proof and the facts the analysis inherits, then hand over to Sherif.");
}

// =============== 11. SECTION 02 DIVIDER + FRAME ===============
pres.addSection({ title: "02 — Exploratory data analysis" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "02 — Exploratory data analysis" });
  logoCard(s, 0.55, 0.4, 1.15);
  t(s, "02", { x: 8.3, y: 0.1, w: 5.0, h: 2.6, fontFace: THEME.headFontFace, fontSize: 210, bold: true, color: GHOST, align: "right" });
  t(s, "Exploratory data analysis", { x: 0.55, y: 2.75, w: 7.2, h: 1.5, fontFace: THEME.headFontFace, fontSize: 44, bold: true, color: CARD });
  t(s, "Distributions, behaviour and outcomes, equity, temporal shape, and prediction.", {
    x: 0.55, y: 4.35, w: 6.9, h: 0.75, fontSize: 15.5, color: ICE });
  t(s, "Mohamed Sherif", { x: 0.55, y: 5.45, w: 6, h: 0.4, fontSize: 13, bold: true, color: CARD });
  progress(s, 2);
  insideCard(s, ["Distributions, with the MNAR caveat", "Behaviour and outcomes", "Equity and temporal shape", "Prediction and calibration"]);
  s.addNotes("Sherif's section starts here.");
}
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "02 — Exploratory data analysis" });
  t(s, "Exploratory data analysis · Mohamed Sherif", { x: 0.55, y: 0.26, w: 11.2, h: 0.55, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
  brand(s);
  t(s, "Slides for this section go here.", { x: 0.55, y: 3.4, w: 12.23, h: 0.5, align: "center", fontSize: 15, color: MUTE });
  s.addNotes("Reserved for Mohamed Sherif's EDA slides.");
}

// =============== 12. SECTION 03 DIVIDER + FRAME ===============
pres.addSection({ title: "03 — Dashboard walkthrough" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "03 — Dashboard walkthrough" });
  logoCard(s, 0.55, 0.4, 1.15);
  t(s, "03", { x: 8.3, y: 0.1, w: 5.0, h: 2.6, fontFace: THEME.headFontFace, fontSize: 210, bold: true, color: GHOST, align: "right" });
  t(s, "Dashboard walkthrough", { x: 0.55, y: 2.75, w: 7.2, h: 1.5, fontFace: THEME.headFontFace, fontSize: 44, bold: true, color: CARD });
  t(s, "Three personas: student, instructor, college, all reading the same cleaned data.", {
    x: 0.55, y: 4.35, w: 6.9, h: 0.75, fontSize: 15.5, color: ICE });
  t(s, "Doaa Mostafa", { x: 0.55, y: 5.45, w: 6, h: 0.4, fontSize: 13, bold: true, color: CARD });
  progress(s, 3);
  insideCard(s, ["The student's week", "The instructor's class", "The college's campus"]);
  s.addNotes("Doaa's section starts here.");
}
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "03 — Dashboard walkthrough" });
  t(s, "Dashboard walkthrough · Doaa Mostafa", { x: 0.55, y: 0.26, w: 11.2, h: 0.55, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
  brand(s);
  t(s, "Slides for this section go here.", { x: 0.55, y: 3.4, w: 12.23, h: 0.5, align: "center", fontSize: 15, color: MUTE });
  s.addNotes("Reserved for Doaa Mostafa's dashboard slides.");
}

// =============== 13. CLOSING ===============
pres.addSection({ title: "Closing" });
{
  const s = pres.addSlide({ masterName: "Dark", sectionTitle: "Closing" });
  logoCard(s, 0.55, 0.4, 1.15);
  browserFrame(s, 7.65, 1.5, 5.2, SHOT_ROSTER, 1280, 900);
  t(s, "Thank you", { x: 0.55, y: 2.45, w: 6.8, h: 1.05, fontFace: THEME.headFontFace, fontSize: 54, bold: true, color: CARD });
  t(s, "Questions? The dashboard is live if you'd rather poke it than ask.", { x: 0.55, y: 3.65, w: 6.6, h: 0.75, fontSize: 16, color: ICE });
  t(s, "github.com/Omar-Afifi-Salama/MyCampus", { x: 0.55, y: 4.6, w: 6.8, h: 0.4, fontSize: 14, bold: true, color: CARD });
  t(s, "Omar Afifi · Mohamed Sherif · Doaa Mostafa", { x: 0.55, y: 5.15, w: 6.8, h: 0.4, fontSize: 12, color: DIM });
  s.addNotes("Close. Point people to the repo and the live dashboard.");
}

await pres.writeFile({ fileName: OUT });
console.log("written:", OUT, fs.statSync(OUT).size, "bytes");
