// make_deck.mjs — AMS 1910 project-discussion deck, styled to match the MyCampus dashboard:
// navy #0A1172 chrome, #F1F3F6 background, white cards, Okabe-Ito chart colors, stat-tile motif.
// Omar's part (Data Generation & Cleaning) is fully built; EDA + Dashboard get a divider and a frame.
import pptxgen from "pptxgenjs";
import * as fs from "fs";
import * as path from "path";
import { fileURLToPath } from "url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LOGO = path.join(HERE, "edin_logo.png"); // 1983x1124, transparent bg
const OUT = path.join(HERE, "AMS1910_Project_Discussion.pptx");

// ---- site palette (dashboard/src/index.css + ui.tsx) ----
const NAVY = "0A1172", INK = "202124", MUTE = "5F6368", LINE = "DFE3E8",
  BG = "F1F3F6", CARD = "FFFFFF", ACCENT = "C8500A", ORANGE = "D55E00",
  BLUE = "1B4FB8", GREEN = "009E73", ICE = "CADCFC";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.author = "Group 1";
pres.company = "EDiN Campus";

const THEME = {
  name: "MyCampus EDiN",
  headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: {
    dk1: INK, lt1: CARD, dk2: NAVY, lt2: BG,
    accent1: NAVY, accent2: BLUE, accent3: ACCENT, accent4: GREEN,
    accent5: MUTE, accent6: "9DB8DD", hlink: BLUE, folHlink: MUTE,
  },
};
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };

pres.addSection({ title: "Opening" });

const W = 13.33, H = 7.5;
const FOOTER = "MyCampus · Education & Innovation Campus · AMS 1910 Group 1";

// ---------- helpers ----------
const card = (slide, x, y, w, h, opts = {}) => slide.addShape(pres.ShapeType.roundRect, {
  x, y, w, h, rectRadius: 0.07, fill: { color: opts.fill || CARD },
  line: { color: opts.line || LINE, width: 1 },
  shadow: { type: "outer", color: "9AA4B0", blur: 5, offset: 1, angle: 90, opacity: 0.35 },
  ...opts.extra,
});
const chip = (slide, x, y, label, size = 0.42) => {
  slide.addShape(pres.ShapeType.roundRect, { x, y, w: size, h: size, rectRadius: 0.09, fill: { color: ACCENT } });
  slide.addText(label, { x, y, w: size, h: size, align: "center", valign: "middle",
    fontFace: THEME.headFontFace, fontSize: size >= 0.42 ? 14 : 11, bold: true, color: CARD, margin: 0, isTextBox: true });
};
const t = (slide, text, o) => slide.addText(text, { fontFace: THEME.bodyFontFace, color: INK, isTextBox: true, margin: 0, ...o });

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TitleDark", background: { color: NAVY }, objects: [],
  slideNumber: { x: 12.6, y: 7.05, color: "6C7BC4", fontFace: THEME.bodyFontFace, fontSize: 9 },
});
pres.defineSlideMaster({
  title: "SectionDark", background: { color: NAVY },
  objects: [
    { text: { text: FOOTER, options: { x: 0.55, y: 7.02, w: 9, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 9, color: "6C7BC4", isTextBox: true, margin: 0 } } },
  ],
  slideNumber: { x: 12.6, y: 7.05, color: "6C7BC4", fontFace: THEME.bodyFontFace, fontSize: 9 },
});
pres.defineSlideMaster({
  title: "Content", background: { color: BG },
  objects: [
    { text: { text: FOOTER, options: { x: 0.55, y: 7.02, w: 9, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 9, color: MUTE, isTextBox: true, margin: 0 } } },
  ],
  slideNumber: { x: 12.6, y: 7.05, color: MUTE, fontFace: THEME.bodyFontFace, fontSize: 9 },
});
pres.defineSlideMaster({
  title: "Frame", background: { color: BG },
  objects: [
    { text: { text: FOOTER, options: { x: 0.55, y: 7.02, w: 9, h: 0.3, fontFace: THEME.bodyFontFace, fontSize: 9, color: MUTE, isTextBox: true, margin: 0 } } },
  ],
  slideNumber: { x: 12.6, y: 7.05, color: MUTE, fontFace: THEME.bodyFontFace, fontSize: 9 },
});

const logoCard = (slide, x, y, w) => {
  const h = w / 1.764;
  card(slide, x - 0.12, y - 0.12, w + 0.24, h + 0.24);
  slide.addImage({ path: LOGO, x, y, w, h });
};

// =============== 1. TITLE ===============
{
  const s = pres.addSlide({ masterName: "TitleDark", sectionTitle: "Opening" });
  logoCard(s, 0.55, 0.45, 1.55);
  t(s, "MyCampus", { x: 0.55, y: 2.35, w: 12.2, h: 1.05, fontFace: THEME.headFontFace, fontSize: 60, bold: true, color: CARD });
  t(s, "A synthetic campus, provably cleaned, analyzed and dashboarded", {
    x: 0.55, y: 3.45, w: 11.5, h: 0.55, fontSize: 20, color: ICE });
  t(s, "Project discussion · Phase III + IV", { x: 0.55, y: 4.15, w: 9, h: 0.4, fontSize: 14, color: "8B9BE8" });
  t(s, [
    { text: "Omar Afifi", options: { bold: true, color: CARD } },
    { text: "  ·  Mohamed Sherif  ·  Doaa Mostafa", options: { color: ICE } },
  ], { x: 0.55, y: 5.6, w: 11, h: 0.4, fontSize: 16 });
  t(s, "Education & Innovation Campus — seed \"MyCampus\" — December 2026", {
    x: 0.55, y: 6.05, w: 10, h: 0.35, fontSize: 12, color: "6C7BC4" });
  s.addNotes("Welcome. Three parts today: how we built and cleaned the data (Omar), what the analysis found (Sherif), and the dashboard itself (Doaa). Everything on screen is generated from seed 'MyCampus' — fully reproducible.");
}

// =============== 2. AGENDA ===============
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "Opening" });
  t(s, "Today, in three parts", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6,
    fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const parts = [
    ["01", "Data generation & cleaning", "Omar Afifi", "The synthetic world, every problem we plant in it, and the provable clean", true],
    ["02", "Exploratory data analysis", "Mohamed Sherif", "Distributions, behaviour and outcomes, equity, temporal shape, prediction", false],
    ["03", "Dashboard walkthrough", "Doaa Mostafa", "Three personas — student, instructor, college — live on the same data", false],
  ];
  parts.forEach((p, i) => {
    const x = 0.55 + i * 4.18, y = 1.55, w = 3.94, h = 4.6;
    card(s, x, y, w, h);
    chip(s, x + 0.35, y + 0.4, p[0]);
    t(s, p[1], { x: x + 0.35, y: y + 1.05, w: w - 0.7, h: 1.0, fontFace: THEME.headFontFace, fontSize: 19, bold: true, color: NAVY });
    t(s, p[2], { x: x + 0.35, y: y + 2.15, w: w - 0.7, h: 0.4, fontSize: 14, bold: true, color: INK });
    t(s, p[3], { x: x + 0.35, y: y + 2.6, w: w - 0.7, h: 1.35, fontSize: 12.5, color: MUTE });
    if (p[4]) {
      s.addShape(pres.ShapeType.roundRect, { x: x + 0.35, y: y + h - 0.75, w: 1.85, h: 0.4, rectRadius: 0.18, fill: { color: ACCENT } });
      t(s, "presented today", { x: x + 0.35, y: y + h - 0.75, w: 1.85, h: 0.4, align: "center", valign: "middle", fontSize: 10.5, bold: true, color: CARD });
    } else {
      s.addShape(pres.ShapeType.roundRect, { x: x + 0.35, y: y + h - 0.75, w: 1.85, h: 0.4, rectRadius: 0.18, fill: { color: BG }, line: { color: LINE, width: 1 } });
      t(s, "follows in this deck", { x: x + 0.35, y: y + h - 0.75, w: 1.85, h: 0.4, align: "center", valign: "middle", fontSize: 10.5, bold: true, color: MUTE });
    }
  });
  t(s, "One dataset runs through all three parts: the cleaned layer is the only thing every screen and statistic reads.", {
    x: 0.55, y: 6.45, w: 12.2, h: 0.4, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("Same data spine for everything. Part 1 is mine; parts 2 and 3 have their opening slides and will be filled by Sherif and Doaa.");
}

// =============== SECTION 01 ===============
pres.addSection({ title: "01 — Data generation & cleaning" });
{
  const s = pres.addSlide({ masterName: "SectionDark", sectionTitle: "01 — Data generation & cleaning" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "01", { x: 0.55, y: 2.5, w: 3, h: 1.5, fontFace: THEME.headFontFace, fontSize: 96, bold: true, color: ORANGE });
  t(s, "Data generation & cleaning", { x: 0.55, y: 4.15, w: 12, h: 0.8, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: CARD });
  t(s, "A campus built from a seed, a dozen problems planted on purpose, and a clean that has to prove itself — presented by Omar Afifi", {
    x: 0.55, y: 5.1, w: 10.5, h: 0.8, fontSize: 16, color: ICE });
  s.addNotes("Section 1: why we generate our own data, what we plant in it, how we clean it, and how we prove the clean worked.");
}

// ---- 4. why synthetic ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "Why we built our own campus", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const items = [
    ["", "No real student data", "Everything is synthetic — no ethics clearance, no privacy risk, and nothing about a real person is ever at stake."],
    ["", "One seed, one truth", "Seed \"MyCampus\". Every run regenerates the identical world, so every number in the report and on every dashboard screen can be reproduced."],
    ["", "Planted, provable flaws", "Because we create the problems ourselves, we hold the answer key: every fix can be measured against the pristine original instead of guessed at."],
  ];
  items.forEach((it, i) => {
    const x = 0.55 + i * 4.18, y = 1.6, w = 3.94, h = 3.9;
    card(s, x, y, w, h);
    chip(s, x + 0.35, y + 0.4, String(i + 1));
    t(s, it[1], { x: x + 0.35, y: y + 1.05, w: w - 0.7, h: 0.85, fontFace: THEME.headFontFace, fontSize: 17, bold: true, color: NAVY });
    t(s, it[2], { x: x + 0.35, y: y + 1.95, w: w - 0.7, h: 1.75, fontSize: 12.5, color: INK });
  });
  t(s, "The generator is our own code (12 tables, deterministic RNG) — the same contract a real campus warehouse would give us, minus the risk.", {
    x: 0.55, y: 5.9, w: 12.2, h: 0.5, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("Synthetic is a design decision, not a limitation: it is what makes the cleaning gradeable. We hold the pristine truth and can measure every recovery against it.");
}

// ---- 5. world at a glance ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "The world at a glance", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const tiles = [
    ["2,000", "students", "ability & background drawn per student"],
    ["80", "instructors", "across 8 departments"],
    ["40", "modules", "credit-bearing courses, ART to MTH"],
    ["5", "terms", "2024A → 2026A; live term frozen at week 8"],
    ["200", "offerings", "module × term, with 1,800 assessments"],
    ["40,000", "enrollments", "8,000 live this term"],
    ["809,032", "attendance rows", "lecture-level present / late / absent"],
    ["332,882", "submissions", "every graded item, every student"],
  ];
  tiles.forEach((tl, i) => {
    const x = 0.55 + (i % 4) * 3.14, y = i < 4 ? 1.5 : 3.65, w = 2.98, h = 1.9;
    card(s, x, y, w, h);
    t(s, tl[0], { x: x + 0.25, y: y + 0.18, w: w - 0.5, h: 0.62, fontFace: THEME.headFontFace, fontSize: 30, bold: true, color: NAVY });
    t(s, tl[1], { x: x + 0.25, y: y + 0.82, w: w - 0.5, h: 0.32, fontSize: 12.5, bold: true, color: ACCENT });
    t(s, tl[2], { x: x + 0.25, y: y + 1.16, w: w - 0.5, h: 0.62, fontSize: 10.5, color: MUTE });
  });
  t(s, "Plus 3.1M platform-activity rows and a 300-student wellbeing diary (117,600 day-records).", {
    x: 0.55, y: 5.85, w: 12.2, h: 0.4, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("Scale: 4.4M rows across 12 tables after cleaning. The live term 2026A is deliberately frozen at week 8 — the dashboard's 'today'.");
}

// ---- 6. pipeline ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "Four stages, three layers, one seed", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const steps = [
    ["generate_data.py", "pristine world", "data/clean — the answer key, 12 tables, no flaws"],
    ["make_messy.py", "the damaged drop", "data/messy — every planted problem applied in place"],
    ["clean_data.py", "the provable clean", "data/cleaned — 11 deterministic stages, full log"],
    ["quality_checks.py", "the gates", "invariants + 5 checks; the build fails loudly"],
  ];
  steps.forEach((st, i) => {
    const x = 0.55 + i * 3.14, y = 1.6, w = 2.98, h = 2.5;
    card(s, x, y, w, h);
    chip(s, x + 0.25, y + 0.3, String(i + 1), 0.38);
    t(s, st[0], { x: x + 0.25, y: y + 0.85, w: w - 0.5, h: 0.4, fontFace: THEME.headFontFace, fontSize: 14.5, bold: true, color: NAVY });
    t(s, st[1], { x: x + 0.25, y: y + 1.25, w: w - 0.5, h: 0.35, fontSize: 12, bold: true, color: ACCENT });
    t(s, st[2], { x: x + 0.25, y: y + 1.6, w: w - 0.5, h: 0.85, fontSize: 10.5, color: MUTE });
    if (i < 3) s.addText("→", { x: x + w + 0.0, y: y + 0.95, w: 0.35, h: 0.5, fontSize: 20, bold: true, color: MUTE, align: "center", margin: 0 });
  });
  const rows = [
    ["Layer", "Role", "Shipped as"],
    ["data/clean", "pristine truth — used only to grade the clean", "12 × .csv.gz"],
    ["data/messy", "what a careless warehouse would hand us", "12 × .csv.gz"],
    ["data/cleaned", "the only layer the analysis and dashboard read", "12 × .csv.gz"],
  ];
  s.addTable(rows.map(r => r.map(c => ({ text: c, options: {} }))), {
    x: 0.55, y: 4.55, w: 12.23, colW: [2.6, 7.03, 2.6], rowH: 0.42,
    fontFace: THEME.bodyFontFace, fontSize: 12, color: INK,
    border: { type: "solid", color: LINE, pt: 1 },
    fill: { color: CARD },
    margin: [4, 8, 4, 8],
  });
  s.addNotes("Deterministic end to end. The pristine layer is quarantined: it appears exactly twice in the analysis — as the MNAR answer key and the missingness staircase.");
}

// ---- 7. realism ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "Realism is engineered, not assumed", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const rows = [
    ["Ability × affinity", "every student carries ability and per-course affinity; scores come from the person, not a dice roll"],
    ["Modules have moods", "each module carries a ±6-point difficulty offset — hard modules stay hard every term"],
    ["The term has a shape", "week-6 deadline wall, a dip that week, an empty reading week, sleep that drops 0.38 h under deadline load"],
    ["Engagement pays", "platform clicks, attendance and regularity move the standing — the gradient the EDA later finds is planted in"],
    ["Scores go missing the way they do in real life", "low scores vanish far more often (MNAR) — the bias every later number has to survive"],
  ];
  rows.forEach((r, i) => {
    const y = 1.5 + i * 1.06;
    card(s, 0.55, y, 12.23, 0.92);
    chip(s, 0.8, y + 0.25, String(i + 1), 0.4);
    t(s, r[0], { x: 1.45, y: y + 0.12, w: 4.15, h: 0.7, fontFace: THEME.headFontFace, fontSize: 14.5, bold: true, color: NAVY, valign: "middle" });
    t(s, r[1], { x: 5.75, y: y + 0.12, w: 6.85, h: 0.7, fontSize: 12, color: INK, valign: "middle" });
  });
  s.addNotes("The behavioural relationships are planted deliberately: the EDA should find them, and if it doesn't, the generator is wrong. That's the value of synthetic data — you can test your analysis on known truth.");
}

// ---- 8. planted problems 1 ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "What we plant: validity & structure", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const rows = [
    ["Problem", "Where", "Scale", "Why it's realistic"],
    ["Garbage tokens — \"n/a\", \"-\", \"NULL\"", "students, modules, activity", "≈7,060 cells", "the classic warehouse placeholder"],
    ["Impossible values", "GPA > 4 · stress 0 / 7 · score 999", "615 cells", "out-of-range entry errors"],
    ["Assessment weights that don't sum to 100", "4 offerings sum to 92", "4 offerings", "misconfigured gradebooks"],
    ["Backdated hand-ins", "submitted before the due date", "40 rows", "clock / timezone defects"],
    ["Orphan foreign keys", "attendance & submissions", "40 rows", "rows pointing at deleted records"],
  ];
  s.addTable(rows.map(r => r.map(c => ({ text: c, options: {} }))), {
    x: 0.55, y: 1.55, w: 12.23, colW: [3.9, 3.0, 1.8, 3.53], rowH: 0.62,
    fontFace: THEME.bodyFontFace, fontSize: 11.5, color: INK,
    border: { type: "solid", color: LINE, pt: 1 }, fill: { color: CARD }, margin: [4, 8, 4, 8],
  });
  t(s, "Every one of these is a decision the cleaner must make — and every decision is logged, stage by stage.", {
    x: 0.55, y: 5.75, w: 12.2, h: 0.4, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("Each problem is planted at a known scale, so the cleaning report can state exactly how many cells it fixed and how many it left.");
}

// ---- 9. planted problems 2 ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "What we plant: messy realism", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const rows = [
    ["Problem", "Where", "Scale", "Why it's realistic"],
    ["Duplicate rows", "activity + submissions, exact and conflicting", "14,396 rows", "double-logged events, conflicting rewrites"],
    ["EU-format dates", "lectures + submissions", "6,741 values", "mixed locale exports"],
    ["Wrong units", "sleep recorded in minutes", "941 rows", "two devices, two conventions"],
    ["Systematic sensor error", "device A reads sleep 0.70 h low", "every device-A row", "biased instruments, not random noise"],
    ["Bot bursts + a contextual spike", "activity; ART230's reading week runs ~8×", "14 rows · 1 flag", "scripts and a genuine anomaly"],
  ];
  s.addTable(rows.map(r => r.map(c => ({ text: c, options: {} }))), {
    x: 0.55, y: 1.55, w: 12.23, colW: [3.6, 3.3, 1.9, 3.43], rowH: 0.62,
    fontFace: THEME.bodyFontFace, fontSize: 11.5, color: INK,
    border: { type: "solid", color: LINE, pt: 1 }, fill: { color: CARD }, margin: [4, 8, 4, 8],
  });
  t(s, "The ART230 reading-week spike is planted once and kept: spotting a course-wide pattern is a different skill from catching a bad cell.", {
    x: 0.55, y: 5.75, w: 12.2, h: 0.4, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("Units and sensor bias are the sneaky ones: 941 sleep rows in minutes, and a systematic -0.70 h offset on device A that has to be estimated from matched days, not guessed.");
}

// ---- 10. missingness MCAR/MAR/MNAR ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "Missingness, by design", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const cards = [
    ["MCAR", "Pure chance", "≈1.5% of wellbeing diary cells blank at random.", "Safe to fill: the median of the same student's ±5-day window, with the student's overall median as fallback. Hit rate is measured against the truth."],
    ["MAR", "Follows a visible column", "IMD band missing for ≈28% of commuting students.", "Fillable from what we can see: the most common band among students in the same region — keeps the equity analysis possible, honestly."],
    ["MNAR", "Depends on the value itself", "15.7% of submission scores missing — almost all of them low.", "Never filled. Any inserted value would drag survivors toward the low tail and manufacture success. We report the damage instead."],
  ];
  cards.forEach((c, i) => {
    const x = 0.55 + i * 4.18, y = 1.55, w = 3.94, h = 4.7;
    card(s, x, y, w, h);
    s.addShape(pres.ShapeType.roundRect, { x: x + 0.35, y: y + 0.35, w: 1.25, h: 0.5, rectRadius: 0.1, fill: { color: i === 2 ? ACCENT : NAVY } });
    t(s, c[0], { x: x + 0.35, y: y + 0.35, w: 1.25, h: 0.5, align: "center", valign: "middle", fontFace: THEME.headFontFace, fontSize: 14, bold: true, color: CARD });
    t(s, c[1], { x: x + 0.35, y: y + 1.05, w: w - 0.7, h: 0.4, fontSize: 13, bold: true, color: INK });
    t(s, c[2], { x: x + 0.35, y: y + 1.5, w: w - 0.7, h: 0.85, fontSize: 12.5, bold: true, color: i === 2 ? ACCENT : NAVY });
    t(s, c[3], { x: x + 0.35, y: y + 2.45, w: w - 0.7, h: 2.0, fontSize: 12, color: MUTE });
  });
  s.addNotes("The three missingness mechanisms get three different policies — fill, fill-with-care, never fill. The MNAR policy is the project's defining stance.");
}

// ---- 11. MNAR staircase ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "The MNAR staircase — what missingness did to our grades", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  card(s, 0.55, 1.5, 7.6, 4.85);
  t(s, "Share of true scores that go missing, by score band", { x: 0.85, y: 1.7, w: 7.0, h: 0.35, fontSize: 13, bold: true, color: INK });
  s.addChart(pres.ChartType.bar, [{
    name: "Missing %", labels: ["0–39", "40–59", "60–79", "80–100"], values: [95.9, 57.2, 10.1, 0.6],
  }], {
    x: 0.85, y: 2.15, w: 7.0, h: 3.9, barDir: "col", barGapWidthPct: 60,
    chartColors: [NAVY], chartColorsOpacity: 100,
    showTitle: false, showLegend: false, showValue: true,
    dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "0.0\"%\"",
    catAxisLabelColor: MUTE, catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 11, catAxisLineColor: LINE,
    valAxisLabelColor: MUTE, valAxisLabelFontFace: "+mn-lt", valAxisLabelFontSize: 10, valAxisMaxVal: 100, valAxisMinVal: 0,
    valGridLine: { color: LINE, size: 1 }, catGridLine: { style: "none" },
    valAxisTitle: "missing (%)", showValAxisTitle: true, valAxisTitleColor: MUTE, valAxisTitleFontSize: 10,
  });
  const right = [
    ["+3.17 pts", "recorded averages run above the pristine truth — survivor bias, quantified, published"],
    ["52,113", "planted-missing scores left NULL of 52,247 — the rest died with dropped duplicate/orphan rows"],
    ["0", "scores imputed. The staircase is why: filling would invent passes that never happened"],
  ];
  right.forEach((r, i) => {
    const y = 1.5 + i * 1.67;
    card(s, 8.4, y, 4.38, 1.5);
    t(s, r[0], { x: 8.68, y: y + 0.14, w: 3.85, h: 0.55, fontFace: THEME.headFontFace, fontSize: 24, bold: true, color: i === 0 ? ACCENT : NAVY });
    t(s, r[1], { x: 8.68, y: y + 0.68, w: 3.85, h: 0.75, fontSize: 10.5, color: MUTE });
  });
  t(s, "Sub-40 scores are 96% gone; 80+ scores survive 99.4% of the time. Missingness depends on the value itself — that is the fingerprint of MNAR.", {
    x: 0.55, y: 6.5, w: 12.2, h: 0.4, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("Joining the cleaned layer to the pristine answer key measures exactly what missingness did: the observed mean runs 3.17 points high. Outcome rates (who passed) are unaffected — levels are biased, rates are not.");
}

// ---- 12. cleaning stages ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "The clean: eleven logged stages", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const rows = [
    ["Stage", "What it does", "Headline count"],
    ["S0 · Load", "empty cells stay empty — a sentinel keeps '' distinct from a real blank", "—"],
    ["S1 · Label chaos", "gender / region spelling variants re-coded to the canonical label", "120 cells"],
    ["S2 · Garbage cells", "placeholder tokens nulled; honest business blanks kept NULL", "7,060 tokens"],
    ["S3 · EU dates", "DD/MM rewrites detected by day>12 evidence, converted to ISO", "6,741 dates"],
    ["S4 · Validity", "impossible values nulled; four gradebooks rescaled to 100", "615 + 4"],
    ["S5 · Duplicates", "exact grain dupes and conflicting rewrites removed by rule", "14,396 rows"],
    ["S6 · Orphan FKs", "rows pointing at deleted lectures / assessments dropped", "40 rows"],
    ["S7 · Unit chaos", "sleep in minutes converted (÷60) — never guessed, measured", "922 values"],
    ["S8 · Systematic error", "device-A sleep offset estimated on matched days and removed", "72,246 rows"],
    ["S9 · Missing data", "MCAR window-median, MAR mode-by-region, MNAR left null", "52,113 left null"],
    ["S10 · Outliers", "bot bursts removed; the ART230 spike flagged, not deleted", "14 rows · 1 flag"],
  ];
  s.addTable(rows.map(r => r.map(c => ({ text: c, options: {} }))), {
    x: 0.55, y: 1.45, w: 12.23, colW: [2.35, 7.53, 2.35], rowH: 0.455,
    fontFace: THEME.bodyFontFace, fontSize: 10.5, color: INK,
    border: { type: "solid", color: LINE, pt: 1 }, fill: { color: CARD }, margin: [3, 8, 3, 8],
  });
  s.addNotes("Eleven stages, one log: every row the cleaner touches is counted and justified. This table is the short version of the Phase 2 report.");
}

// ---- 13. what we refuse to fill ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "The line we don't cross: scores are never filled", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  card(s, 0.55, 1.55, 7.6, 2.6);
  t(s, "\"Any number we insert would be a guess — and because the missing scores are mostly low ones, the guess would make the whole course look better than it really is.\"",
    { x: 0.9, y: 1.8, w: 6.9, h: 1.6, fontSize: 15.5, italic: true, color: NAVY });
  t(s, "— cleaning report, Stage S9", { x: 0.9, y: 3.55, w: 6.9, h: 0.35, fontSize: 11, color: MUTE });
  const right = [
    ["Standings use graded weight only", "a student's standing divides earned points by graded weight — missing work never counts as zero, and never as a made-up mark"],
    ["Averages carry a published bias", "every mean is ~3.2 points optimistic; the number travels with the statistic instead of being imputed away"],
    ["Outcome rates stay honest", "who passed and who withdrew are unaffected — the bias moves levels, not rates"],
  ];
  right.forEach((r, i) => {
    const y = 1.55 + i * 1.62;
    card(s, 8.4, y, 4.38, 1.45);
    t(s, r[0], { x: 8.68, y: y + 0.12, w: 3.85, h: 0.55, fontFace: THEME.headFontFace, fontSize: 13, bold: true, color: NAVY });
    t(s, r[1], { x: 8.68, y: y + 0.62, w: 3.85, h: 0.8, fontSize: 10.5, color: MUTE });
  });
  card(s, 0.55, 4.4, 7.6, 2.15);
  t(s, "What filling would have done", { x: 0.9, y: 4.6, w: 6.9, h: 0.35, fontSize: 13, bold: true, color: ACCENT });
  const bullets = [
    "imputing the overall mean would drag every missing low score UP to ~76 — a campus with no struggling students at all",
    "the MNAR staircase would disappear from every histogram, and the equity analysis would inherit the invented marks",
  ];
  bullets.forEach((b, i) => {
    t(s, "•  " + b, { x: 0.9, y: 5.0 + i * 0.62, w: 6.9, h: 0.6, fontSize: 12, color: INK });
  });
  s.addNotes("The stance in one line: we publish bias instead of imputing it away. Every consumer of the cleaned layer — EDA, models, dashboard — inherits the same honest rule.");
}

// ---- 14. what the cleaner removed ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "What the clean actually touched", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  card(s, 0.55, 1.5, 7.6, 4.85);
  t(s, "Rows and cells fixed, by problem", { x: 0.85, y: 1.7, w: 7.0, h: 0.35, fontSize: 13, bold: true, color: INK });
  s.addChart(pres.ChartType.bar, [{
    name: "Fixed", labels: ["Bot-burst rows", "Orphans & backdated", "Impossible values", "EU-format dates", "Garbage tokens", "Duplicate rows"],
    values: [14, 80, 615, 6741, 7060, 14396],
  }], {
    x: 0.85, y: 2.15, w: 7.0, h: 3.9, barDir: "bar", barGapWidthPct: 50,
    chartColors: [BLUE], showTitle: false, showLegend: false, showValue: true,
    dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "#,##0",
    catAxisLabelColor: MUTE, catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 11, catAxisLineColor: LINE,
    valAxisLabelColor: MUTE, valAxisLabelFontFace: "+mn-lt", valAxisLabelFontSize: 10, valAxisHidden: true,
    valGridLine: { style: "none" }, catGridLine: { style: "none" },
  });
  const right = [
    ["÷60", "922 sleep values converted from minutes to hours — the unit evidence, not a hunch"],
    ["−0.70 h", "device-A sleep offset estimated on matched days, then removed from 72,246 rows"],
    ["120 →", "label variants re-coded; activity row count settles at 3,102,360"],
  ];
  right.forEach((r, i) => {
    const y = 1.5 + i * 1.67;
    card(s, 8.4, y, 4.38, 1.5);
    t(s, r[0], { x: 8.68, y: y + 0.14, w: 3.85, h: 0.55, fontFace: THEME.headFontFace, fontSize: 24, bold: true, color: NAVY });
    t(s, r[1], { x: 8.68, y: y + 0.68, w: 3.85, h: 0.75, fontSize: 10.5, color: MUTE });
  });
  t(s, "Everything removed is counted in the log; everything kept is justified. Removal is the exception, not the habit.", {
    x: 0.55, y: 6.5, w: 12.2, h: 0.4, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("Note the scale difference: structural fixes are thousands of rows; deletion is tens. A cleaner that deletes eagerly is a cleaner you can't trust.");
}

// ---- 15. kept on purpose ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "What we deliberately kept", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const items = [
    ["The ART230 anomaly", "A whole course's reading week running ~8× its normal clicks. Every day in it is plausible — the pattern is the anomaly. It stays, flagged, because silently deleting a course's evidence is worse than a visible flag."],
    ["41 zero scores", "A 0 is possible — an unlimit-resit or a true blank paper. Tail values are real data; 999 is the defect. We keep the tail, kill the defect."],
    ["Honest nulls", "Nobody in this campus ever submits late — all 280,714 graded hand-ins sit inside their due window. The late group is empty, and we report the null instead of manufacturing a difference."],
    ["The messy layer itself", "We ship all three layers. Anyone can diff messy against cleaned and audit every decision the pipeline made."],
  ];
  items.forEach((it, i) => {
    const x = 0.55 + (i % 2) * 6.22, y = i < 2 ? 1.55 : 4.15, w = 6.0, h = 2.4;
    card(s, x, y, w, h);
    chip(s, x + 0.3, y + 0.3, String(i + 1), 0.38);
    t(s, it[0], { x: x + 0.85, y: y + 0.28, w: w - 1.15, h: 0.45, fontFace: THEME.headFontFace, fontSize: 15, bold: true, color: NAVY, valign: "middle" });
    t(s, it[1], { x: x + 0.3, y: y + 0.9, w: w - 0.6, h: 1.4, fontSize: 11.5, color: INK });
  });
  s.addNotes("Cleaning is not deletion. The anomalies we keep are the interesting findings — ART230 shows up again in the temporal section as the per-offering scan's catch.");
}

// ---- 16. quality gates ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "Proving it: the quality gates", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const tiles = [
    ["5 / 5", "checks pass on the cleaned layer", "PK uniqueness, ranges, FK integrity, headers, volume — the build fails loudly"],
    ["100%", "primary keys unique", "every table, no null keys, no duplicate rows after S5"],
    ["Exact", "frozen headers", "column names and order verified against the contract on every write"],
    ["40+", "fail-loud invariants", "row volumes, sober means, score bounds — the generator asserts its own sanity"],
  ];
  tiles.forEach((tl, i) => {
    const x = 0.55 + (i % 4) * 3.14, y = 1.55, w = 2.98, h = 2.1;
    card(s, x, y, w, h);
    t(s, tl[0], { x: x + 0.25, y: y + 0.16, w: w - 0.5, h: 0.55, fontFace: THEME.headFontFace, fontSize: 26, bold: true, color: i === 0 ? ACCENT : NAVY });
    t(s, tl[1], { x: x + 0.25, y: y + 0.74, w: w - 0.5, h: 0.35, fontSize: 11.5, bold: true, color: INK });
    t(s, tl[2], { x: x + 0.25, y: y + 1.1, w: w - 0.5, h: 0.9, fontSize: 10, color: MUTE });
  });
  const rows = [
    ["Table", "In", "Out", "What changed"],
    ["activity", "3,119,512", "3,102,360", "dupes, unattributable rows, bot bursts"],
    ["submissions", "333,881", "332,827", "dupes, backdated, orphans — and 52,113 scores honestly NULL"],
    ["attendance", "809,032", "809,007", "orphan lecture rows dropped"],
    ["all other tables", "—", "—", "every row preserved; only cell-level fixes"],
  ];
  s.addTable(rows.map(r => r.map(c => ({ text: c, options: {} }))), {
    x: 0.55, y: 4.0, w: 12.23, colW: [2.4, 2.4, 2.4, 5.03], rowH: 0.5,
    fontFace: THEME.bodyFontFace, fontSize: 11.5, color: INK,
    border: { type: "solid", color: LINE, pt: 1 }, fill: { color: CARD }, margin: [4, 8, 4, 8],
  });
  s.addNotes("In-vs-out counts are the accountability view: the cleaner touches almost nothing structurally, and every difference is explained in the log.");
}

// ---- 17. deliverables ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "What ships from this stage", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const items = [
    ["Three gzipped layers", "12 tables each in data/clean, data/messy, data/cleaned — git-friendly, loader prefers local .csv and falls back to .csv.gz"],
    ["The cleaning report", "problem → detection rule → fix → proof, per stage, in markdown, Word and PDF"],
    ["A live JSON layer", "2,364 files feed the React dashboard — every screen reads only the cleaned layer"],
    ["Seeded reproducibility", "run generate → messy → clean → checks and get this exact world back, every time"],
  ];
  items.forEach((it, i) => {
    const x = 0.55 + (i % 2) * 6.22, y = i < 2 ? 1.55 : 4.15, w = 6.0, h = 2.4;
    card(s, x, y, w, h);
    chip(s, x + 0.3, y + 0.3, String(i + 1), 0.38);
    t(s, it[0], { x: x + 0.85, y: y + 0.28, w: w - 1.15, h: 0.45, fontFace: THEME.headFontFace, fontSize: 15, bold: true, color: NAVY, valign: "middle" });
    t(s, it[1], { x: x + 0.3, y: y + 0.9, w: w - 0.6, h: 1.4, fontSize: 11.5, color: INK });
  });
  t(s, "Everything above is in the repository and the submission pack — no step of the pipeline is a black box.", {
    x: 0.55, y: 6.75, w: 12.2, h: 0.35, fontSize: 12.5, italic: true, color: MUTE });
  s.addNotes("The cleaned layer is the handoff. Everything downstream — EDA, models, dashboard — reads only data/cleaned.");
}

// ---- 18. handoff ----
{
  const s = pres.addSlide({ masterName: "Content", sectionTitle: "01 — Data generation & cleaning" });
  t(s, "Handoff: what the analysis inherits", { placeholder: "title", x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 28, bold: true, color: NAVY });
  const rows = [
    ["75.7%", "observed mean score — read every average with the +3.17 MNAR caveat in mind"],
    ["15.7%", "of submission scores missing, 96% of true sub-40 gone — histograms carry a trimmed left tail"],
    ["Week 8", "the live term 2026A is frozen here — outcomes are known for 4 completed terms only"],
    ["300", "self-selected diary students — wellbeing findings describe them, not the campus"],
  ];
  rows.forEach((r, i) => {
    const x = 0.55 + (i % 2) * 6.22, y = i < 2 ? 1.55 : 3.6, w = 6.0, h = 1.85;
    card(s, x, y, w, h);
    t(s, r[0], { x: x + 0.3, y: y + 0.16, w: w - 0.6, h: 0.6, fontFace: THEME.headFontFace, fontSize: 30, bold: true, color: NAVY });
    t(s, r[1], { x: x + 0.3, y: y + 0.8, w: w - 0.6, h: 0.95, fontSize: 11.5, color: INK });
  });
  card(s, 0.55, 5.75, 12.23, 1.05);
  t(s, "The rule the next two parts inherit: never impute, always quantify, publish the bias with the number.", {
    x: 0.9, y: 5.95, w: 11.5, h: 0.65, fontSize: 15, bold: true, color: NAVY, valign: "middle" });
  s.addNotes("Four facts to carry into the EDA section — then hand over to Sherif.");
}

// =============== SECTION 02 ===============
pres.addSection({ title: "02 — Exploratory data analysis" });
{
  const s = pres.addSlide({ masterName: "SectionDark", sectionTitle: "02 — Exploratory data analysis" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "02", { x: 0.55, y: 2.5, w: 3, h: 1.5, fontFace: THEME.headFontFace, fontSize: 96, bold: true, color: ORANGE });
  t(s, "Exploratory data analysis", { x: 0.55, y: 4.15, w: 12, h: 0.8, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: CARD });
  t(s, "Distributions, behaviour and outcomes, equity, temporal shape, and prediction — presented by Mohamed Sherif", {
    x: 0.55, y: 5.1, w: 10.5, h: 0.8, fontSize: 16, color: ICE });
  s.addNotes("Sherif's section starts here.");
}
{
  const s = pres.addSlide({ masterName: "Frame", sectionTitle: "02 — Exploratory data analysis" });
  t(s, "Exploratory data analysis — Mohamed Sherif", { x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
  t(s, "Slides for this section go here.", { x: 0.55, y: 3.4, w: 12.2, h: 0.5, align: "center", fontSize: 16, color: MUTE });
  s.addNotes("Reserved for Mohamed Sherif's EDA slides.");
}

// =============== SECTION 03 ===============
pres.addSection({ title: "03 — Dashboard walkthrough" });
{
  const s = pres.addSlide({ masterName: "SectionDark", sectionTitle: "03 — Dashboard walkthrough" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "03", { x: 0.55, y: 2.5, w: 3, h: 1.5, fontFace: THEME.headFontFace, fontSize: 96, bold: true, color: ORANGE });
  t(s, "Dashboard walkthrough", { x: 0.55, y: 4.15, w: 12, h: 0.8, fontFace: THEME.headFontFace, fontSize: 40, bold: true, color: CARD });
  t(s, "Three personas — student, instructor, college — reading the same cleaned data — presented by Doaa Mostafa", {
    x: 0.55, y: 5.1, w: 10.5, h: 0.8, fontSize: 16, color: ICE });
  s.addNotes("Doaa's section starts here.");
}
{
  const s = pres.addSlide({ masterName: "Frame", sectionTitle: "03 — Dashboard walkthrough" });
  t(s, "Dashboard walkthrough — Doaa Mostafa", { x: 0.55, y: 0.32, w: 12.2, h: 0.6, fontFace: THEME.headFontFace, fontSize: 22, bold: true, color: NAVY });
  t(s, "Slides for this section go here.", { x: 0.55, y: 3.4, w: 12.2, h: 0.5, align: "center", fontSize: 16, color: MUTE });
  s.addNotes("Reserved for Doaa Mostafa's dashboard slides.");
}

// =============== CLOSING ===============
pres.addSection({ title: "Closing" });
{
  const s = pres.addSlide({ masterName: "SectionDark", sectionTitle: "Closing" });
  logoCard(s, 0.55, 0.45, 1.15);
  t(s, "Thank you", { x: 0.55, y: 2.7, w: 12, h: 1.0, fontFace: THEME.headFontFace, fontSize: 54, bold: true, color: CARD });
  t(s, "Questions — and the dashboard is live if you'd rather poke it than ask.", { x: 0.55, y: 3.85, w: 11, h: 0.5, fontSize: 17, color: ICE });
  t(s, [
    { text: "github.com/Omar-Afifi-Salama/MyCampus", options: { bold: true, color: CARD } },
  ], { x: 0.55, y: 4.6, w: 11, h: 0.4, fontSize: 14 });
  t(s, "Omar Afifi · Mohamed Sherif · Doaa Mostafa — AMS 1910, Education & Innovation Campus", {
    x: 0.55, y: 5.15, w: 11, h: 0.4, fontSize: 12, color: "6C7BC4" });
  s.addNotes("Close. Point people to the repo and the live dashboard.");
}

await pres.writeFile({ fileName: OUT });
console.log("written:", OUT, fs.statSync(OUT).size, "bytes");
