// make_docx.mjs — Phase 4 report: every visualization in the dashboard,
// each shown on its own and explained: why this chart type, what it shows
// in the captured views, and the decision it serves.
// Chart images: phase4/screenshots/ (produced by shoot.mjs, one PNG per chart).
import * as fs from "fs";
import * as path from "path";
import { fileURLToPath } from "url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "..");  // repo root
const HERE = path.dirname(fileURLToPath(import.meta.url));

import * as docx from "docx";

const TEAL = "0F6E6E", INK = "1a1a1a", GREY = "666666", LIGHT = "E8F1F1";
const SHOTS = path.join(HERE, "screenshots");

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
const h1 = (text) => new docx.Paragraph({
  heading: docx.HeadingLevel.HEADING_1, children: [new docx.TextRun(text)],
  spacing: { before: 320, after: 160 },
});
const h2 = (text) => new docx.Paragraph({
  heading: docx.HeadingLevel.HEADING_2, children: [new docx.TextRun(text)],
  spacing: { before: 260, after: 120 },
});
const bullet = (boldLead, rest) => new docx.Paragraph({
  numbering: { reference: "bullets", level: 0 },
  children: [
    new docx.TextRun({ text: boldLead, font: "Cambria", size: 22, bold: true, color: INK }),
    new docx.TextRun({ text: rest, font: "Cambria", size: 22, color: INK }),
  ],
  spacing: { after: 100, line: 276 },
});
const h3 = (text) => new docx.Paragraph({
  heading: docx.HeadingLevel.HEADING_3, children: [new docx.TextRun(text)],
  spacing: { before: 200, after: 100 },
});

// one chart: image + caption; the explanation paragraph is written next to it
const chart = (name, title, explanation, maxW = 470) => {
  figN += 1;
  const file = path.join(SHOTS, name + ".png");
  const { w, h } = pngSize(file);
  const scale = Math.min(maxW / w, 1);
  children.push(h3(`Chart ${figN}: ${title}`));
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

// ---------------- title page ----------------
children.push(
  new docx.Paragraph({
    spacing: { before: 1600, after: 120 }, alignment: docx.AlignmentType.CENTER,
    children: [new docx.TextRun({ text: "AMS 1910 — INTRODUCTION TO DATA SCIENCE", font: "Cambria", size: 20, color: TEAL, bold: true })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 200 },
    border: { bottom: { style: docx.BorderStyle.SINGLE, size: 6, color: TEAL, space: 12 } },
    children: [],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 120 },
    children: [new docx.TextRun({ text: "Phase 4 — The Dashboard's Visualizations", font: "Cambria", size: 52, bold: true, color: INK })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 700 },
    children: [new docx.TextRun({ text: "Every chart in the working dashboard, one at a time — why it looks like that, what it shows, and the decision it serves",
      font: "Cambria", size: 26, italics: true, color: GREY })],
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
      text: "The dashboard reads the cleaned layer from Phase 2 (twelve CSVs) through a Flask backend and "
            + "renders with Chart.js. Each chart below was captured individually from the running "
            + "application (phase4/shoot.mjs) with the numbers visible in the captured views.",
      font: "Cambria", size: 18, italics: true, color: GREY,
    })],
  }),
  new docx.Paragraph({ children: [new docx.PageBreak()] }),
);

// ---------------- 1. introduction ----------------
children.push(h1("1.  Introduction"));
children.push(p("Phase 4 is the dashboard: a working web application over the cleaned dataset, with three "
  + "personas — student, instructor and college. This report documents its visualizations. Every chart is "
  + "shown on its own and explained on its own: why that chart type, what it shows in the captured views, "
  + "and the decision it serves. The screenshots are real captures of the running application, taken with "
  + "a repeatable script; the charts are the exact canvases the browser renders."));
children.push(p("The dashboard came from a stage-1 demo by one teammate — a Flask backend that reads the "
  + "twelve cleaned CSVs with pandas, and a single-page Chart.js frontend. Phase 4 completed the persona "
  + "set (the college screens are new), added charts where a question had no picture, fixed one "
  + "visualization fault the evaluation surfaced, and wrote this per-chart documentation. Nothing in the "
  + "dashboard shows a number that is not computed from the cleaned layer."));
children.push(p("Four rules governed the chart set. The chart type serves the question: a trend gets a "
  + "line, a position gets a histogram, a share gets a stacked bar. The statistic matches the measurement "
  + "level: medians and counts for ordinal scales, mean and median together for skewed ratio variables. "
  + "Honesty notes travel with the chart: the missing-scores bias sits under every class average, absence "
  + "thresholds carry their consequence, association figures say association. And every chart names its "
  + "user: a student, an instructor, or the college."));

// ---------------- 2. how the dashboard works ----------------
children.push(h1("2.  How the dashboard works"));
children.push(p("Flask serves one JSON endpoint per screen; the frontend signs a person in by ID (students "
  + "S0001…, instructors I01…) and renders charts client-side. The college persona is institution-wide and "
  + "opens without a sign-in. Assumptions are written down rather than hidden: today is week 8 of the live "
  + "term 2026A; a blank score on a due item is a missing grade while no submission row means the hand-in "
  + "never happened; a 0 is a real grade, never a placeholder. All action thresholds sit in one config "
  + "file: standing below 60% is at-risk, absence at 20% warns and 25% threatens final-exam eligibility, "
  + "healthy sleep is 7–9 h, the movement goal is 30 min, the degree is 480 credits. The grading "
  + "arithmetic has unit tests (3/3 passing), including the rule that ungraded work stays blank."));
children.push(p("The three personas and their navigation: the student has Home, Courses, Health & wellbeing "
  + "and Status; the instructor has Home, Courses, Needs attention and Teaching history; the college has "
  + "Home, Modules, Equity and Trends. The sections below walk every chart in that order: student charts "
  + "first, then instructor, then college."));

// ---------------- 3. student charts ----------------
children.push(h1("3.  The student's charts"));
children.push(p("The student's decisions are weekly and personal: should I worry about this course, can I "
  + "still reach my target, am I sleeping enough. The captured student is enrolled in BUS205 Marketing "
  + "(live term) with a standing of 59.7% against a class average of 58.1% — a realistic in-between case, "
  + "which is exactly where a dashboard has to be useful."));

children.push(h2("3.1  The course page"));
chart("student_course_f1", "Your score per assessment vs the class average",
  "A line for the student over a dashed class-average line, ordered by due week. A line because the "
  + "question is trajectory across the term, not a ranking: the student reads whether they are drifting "
  + "away from the cohort or holding it. In the captured course the student's quiz 1 (53%) started below "
  + "the class mean, the midterm (66%) beat it, and assignment 2 (60%) landed back on it — the visual "
  + "tells the week-9 student where the drift happened.");
chart("student_course_f2", "Where you stand in the class",
  "The class standing distribution as a histogram with the student's position marked by an orange line. "
  + "A percentile number alone hides the shape: here the student (59.7%) sits just above the class mean "
  + "(58.1%) in the tallest bin, ahead of about 55% of classmates — close to the middle, with the whole "
  + "distribution spread from ~25% to ~80%. The bins also show the trimmed low tail: few recorded "
  + "standings below 30, partly because low scores are the ones missing from the data.");
chart("student_course_f3", "Weekly absence rate",
  "Bars of missed sessions per week, orange when a week crosses the red line, against a 50% axis "
  + "(relaxed from 0–100 this phase so typical weeks read clearly). This student is the warning case: "
  + "35.7% absent overall and 100% in week 6, which is why the red banner sits above the charts — at 25% "
  + "absence the final exam is at risk. The chart's job is to show WHICH weeks were missed, not just how "
  + "much.");
chart("student_course_f4", "Where your course weight stands",
  "One stacked bar: earned (17.9), lost (12.1) and still-to-come (70.0) weight out of 100. The point is "
  + "proportion — most of this course has not happened yet, so the standing is provisional and recoverable. "
  + "A donut was rejected deliberately: a single part-to-whole bar reads faster and scales to the target "
  + "planner below it.");
children.push(h2("3.2  The target planner"));
chart("student_course_f5", "The target planner: pick a final mark, get a per-item roadmap",
  "Choosing a target (60/70/80/90) computes the average needed on the remaining weight and renders an "
  + "item-by-item roadmap: the score needed per item, the points it banks, and the running course total. "
  + "In the capture, 70% needs 75% average on the remaining 70%, and 90% is marked out of reach. It is a "
  + "pure frontend calculation from the weights, so it responds instantly and cannot disagree with the "
  + "recorded grades — the honest version of a what-if simulator.");
children.push(h2("3.3  The per-item histogram"));
chart("student_item_fa", "One assessment clicked: the class distribution with the student's score marked",
  "Clicking any assessment opens the class distribution for that item with the student's own score marked "
  + "in orange, plus a verdict that reads the class median: a low median means the item was hard for "
  + "everyone and a below-average score is framed against that; a high median means the same score is a "
  + "preparation problem. Same data, different sentence — the framing adapts to the class context.");
children.push(h2("3.4  Health & wellbeing"));
children.push(p("Four charts over the opt-in diary (300 students; the page says so and explains itself "
  + "away if the student never joined). The captured student averages 6.5 h of sleep and 29 active "
  + "minutes — below both targets — with stress and mood medians of 3."));
chart("health_f1", "Sleep hours per night",
  "A daily line with a stepped weekly average and the 7–9 h healthy band in orange. The stepped average "
  + "is the readable layer; the thin daily line stays visible so busy nights are not smoothed away. The "
  + "caption counts the nights below the band (24 of 30 for this student) — a count, not a judgement.");
chart("health_f2", "Active minutes per day",
  "The same construction for movement: daily active minutes, the stepped weekly average, and the "
  + "30-minute goal line. 16 of the last 30 days were under the goal.");
chart("health_f3", "Days at each stress level",
  "Stress is ordinal 1–5, so the chart is a frequency count per level with the median in the caption — "
  + "never a mean, because the mean would assume a spacing the scale never declared. The counts also show "
  + "the tail: how many days sat at 4 or 5.");
chart("health_f4", "Days at each mood level",
  "The same treatment for mood (1 = low, 5 = high). Showing stress and mood as twin frequency charts makes "
  + "the inverse relationship visible without computing a single mean.");
children.push(h2("3.5  Status"));
children.push(p("The status screen has no chart by design: a progress bar of credits (completed / in "
  + "progress / remaining toward 480), the results tally, and the full course history. It answers \"where "
  + "do I stand in the degree\" with the same numbers the registry would use."));

// ---------------- 4. instructor charts ----------------
children.push(h1("4.  The instructor's charts"));
children.push(p("The instructor's decisions are about a class and a moment: who needs an email today, which "
  + "item was too hard, is attendance healthy, where next term's crunch weeks are. The captured course is "
  + "COM230 Machine Learning: 275 active students, class average 61.2%, 62 students at 25%+ absence, 4 "
  + "withdrawn."));
children.push(h2("4.1  The course page"));
chart("icourse_f1", "Class grade distribution with the average marked",
  "The standing histogram of the whole class with the average marked by a vertical line. It is the first "
  + "honesty check: the average (61.2%) plus the shape (a long low tail) say more than either alone, and "
  + "the caption counts how many students sit below it (119).");
chart("icourse_f2", "Mean vs median per assessment",
  "Bars for the mean, a dashed line for the median, per graded item. The gap between the two is the skew "
  + "detector: when the median sits below the mean, low scores are pulling the tail. The caption suggests "
  + "re-teaching when the median falls below 60%.");
chart("icourse_f3", "This semester vs past semesters",
  "The course's average standing per term, with the instructor's own semesters shaded darker than "
  + "colleagues'. The question is cohort drift: is this semester different, or is the course itself "
  + "different? Past averages here sit at 60.5–61.5.");
chart("icourse_f4", "Workload: weight due per week",
  "Bars of assessment weight due each week with crunch weeks (≥30%) in orange, plus a cumulative line. "
  + "It answers the planning question — where the term's pressure lands — and doubles as a check on the "
  + "assessment calendar (the reading week carries none).");
chart("icourse_f5", "Class attendance by session",
  "Stacked present/late/absent shares per session, with week/month/all tabs. In the captured month, "
  + "attendance holds near 85% with the late share visible as its own layer — the chart separates the "
  + "\"nearly on time\" students from the truly absent ones.");
chart("icourse_f6", "Platform clicks vs standing",
  "A scatter of total platform clicks against standing with a fitted line and Spearman's ρ = 0.35 in the "
  + "caption — students who use the platform more tend to score higher — and the caption states plainly "
  + "that this shows association, not cause. The evaluation notes a refinement: mean daily clicks would "
  + "be fairer to students with fewer logged days.");
children.push(h2("4.2  The roster and the per-student view"));
children.push(p("Not every decision needs a chart. The roster tiles open searchable lists — everyone, below "
  + "average, absent 25%+, upcoming items — each row clickable into the per-student page, each list "
  + "exportable to CSV. The needs-attention page collects the same rows across all of the instructor's "
  + "current courses with reasons and a priority level."));
chart("icourse_item_fa", "One assessment clicked: the item's distribution with the mean marked",
  "The item's class distribution with full summary statistics in the caption (n, mean, median, SD, range, "
  + "middle half), the below-50 count, and the non-submitter count. An instructor reads this before "
  + "deciding whether an item was unfair or the topic needs re-teaching.");
children.push(p("The needs-attention roster in numbers, for the captured course: 275 active students, "
  + "119 below the class average, 62 at 25%+ absence, each row with reasons (\"standing 49.5%, 29% absent, "
  + "recent drop in scores\") and a priority level. The CSV export means the list leaves the dashboard in "
  + "the shape the instructor already works with."));
children.push(h2("4.3  Teaching history"));
chart("ihistory_f1", "Average standing and pass rate per semester",
  "Two lines over the instructor's terms: average standing and pass rate. The pass-rate line only fills "
  + "in once a semester's final results are out — the current term's points are present but incomplete, "
  + "and the chart says so rather than hiding them.");
chart("ihistory_f2", "Final results per semester",
  "Stacked counts of Distinction, Pass, Fail and Withdrawn per semester. Stacked counts, not percentages, "
  + "so a smaller cohort reads as a smaller bar instead of a fake-looking rate.");

// ---------------- 5. college charts ----------------
children.push(h1("5.  The college's charts"));
children.push(p("The college persona is institution-wide and opens without a sign-in. Its decisions are "
  + "slower and larger: where support goes, whether the college serves every band, how the campus is "
  + "changing. The home screen leads with campus tiles (1,999 students this term, 40 courses, 89.0% "
  + "pass-any, 2.0% withdrawn, 84.8% attendance) and an attention list computed from thresholds: modules "
  + "above the 15% fail line (BIO205 18.4%, COM101 17.7%, MTH205 17.0%, BUS205 16.2%), the equity gap "
  + "against its 5 pp watch line, and the standing data-quality note — 48.1% of submission scores missing, "
  + "the flagged ART230 anomaly preserved on purpose."));
children.push(h2("5.1  Modules"));
chart("clmodules_fC1", "The difficulty league: hardest 5 (red) vs easiest 5 (green)",
  "Mean recorded score per module, hardest at the bottom. The league exists for moderation conversations: "
  + "BIO205 (56.5) versus BUS101 (64.7) is an 8-point spread, and the chart makes it visible without "
  + "ranking a department. The missing-scores caveat sits in the page footnote, because a module's recorded "
  + "average runs high when its low scores vanish.");
chart("clmodules_fC2", "Fail rate per module, watch line at 15%",
  "Every module's share of Fail results, orange above the watch line. The flagged set (BIO205, COM101, "
  + "MTH205, BUS205) is the support-targeting list; the table beside it carries the counts so nobody "
  + "reacts to a rate with an n of 12.");
children.push(h2("5.2  One module"));
chart("clmodule_fC3", "One module's score distribution",
  "The module's graded scores as a histogram. The low tail is partly MNAR — missing scores are mostly low "
  + "ones — so the shape reads optimistic, and the page says so.");
chart("clmodule_fC4", "One module's final results",
  "The module's outcome mix across all completed terms (Pass, Distinction, Fail, Withdrawn), as counts — "
  + "a module-level summary the college can compare against the campus mix of 89.0% pass-any.");
children.push(h2("5.3  Equity"));
chart("cequity_fC5", "Pass-any rate by IMD band",
  "Pass-any per band (1 = most deprived). The pooled gap between bands 8–10 and 1–3 is 4.4 pp (89.9% vs "
  + "85.4% here), and the caption carries the effect size — Cramér's V 0.052, a real but weak association. "
  + "Both halves, always.");
chart("cequity_fC6", "Withdrawal rate by IMD band",
  "The other half of the equity story: withdrawal climbs from 1.2% in band 1 to 4.7% in band 10. "
  + "Deprivation shows up first as leaving, not failing — which changes what support should target.");
children.push(h2("5.4  Trends"));
chart("ctrends_fC7", "Outcome mix per term",
  "Stacked Pass / Distinction / Fail / Withdrawn per term. The stability is the finding: 76.5/12.5/9.0/2.0 "
  + "holds across all completed terms, and the live term is partial by design.");
chart("ctrends_fC8", "Attendance per term",
  "Campus attendance per term: flat at 84.7–84.9%. An honest null — the chart stays in the catalogue so "
  + "the design phase cannot accidentally invent a trend.");
chart("ctrends_fC9", "Engagement per term",
  "Mean clicks per platform record: ~10.5 in completed terms, slightly lower in the live snapshot (partial "
  + "at week 8).");
chart("ctrends_fC10", "When students quit",
  "Withdrawals by term week: an early wave from week 3 (83), a lull, then a rise to 104 in week 9 after "
  + "the midterm. The shape — not the total — is the message: two windows where retention support could "
  + "land.");

// ---------------- 6. honesty ----------------
children.push(h1("6.  Honesty rules on the screen"));
children.push(bullet("Missing is never zero. ", "Ungraded work renders blank and the roadmap treats it as "
  + "weight still in play; a unit test pins the rule (3/3 passing)."));
children.push(bullet("The MNAR note travels with averages. ", "Every class-average chart carries the "
  + "footnote that recorded scores skew high (Phase 3 measured +8.65 points); the college home carries "
  + "the 48.1% counter."));
children.push(bullet("Association says association. ", "The engagement scatter and the equity figures both "
  + "carry the caption; neither is sold as causal."));
children.push(bullet("Small cells stay hidden. ", "Rates for groups under 30 students are suppressed rather "
  + "than shown."));
children.push(bullet("Thresholds are stated. ", "60% risk line, 20%/25% absence, 7–9 h sleep, 30 active "
  + "minutes — visible in the interface language and all in one config file."));

// ---------------- 7. evaluation outcome ----------------
children.push(h1("7.  Evaluation outcome and what changed"));
children.push(p("The evaluation walked every view and judged each chart on decision value, honesty and "
  + "readability. The outcome: one fix applied, everything else kept. The fix — the student's weekly "
  + "absence chart — had a fixed 0–100% axis that made typical bars (~15%) unreadable; it now uses a 50% "
  + "suggested maximum and still scales up for heavy absentees. The screenshot harness (phase4/shoot.mjs) "
  + "was built to capture every chart in one command and re-checked the fix."));
children.push(p("Improvements identified and queued for the next iteration, with the reasons attached: "
  + "deadline-week markers on the student sleep chart (the dips are visible but unexplained in the "
  + "interface), a missing-grade count beside every class average (turning the footnote into a number), "
  + "mean daily clicks instead of raw totals on the engagement scatter (fairer to students with fewer "
  + "logged days), and a trend verdict based on more than the first-vs-last comparison."));

// ---------------- 8. what comes next ----------------
children.push(h1("8.  What comes next"));
children.push(bullet("Prediction layer. ", "The Phase 3 model's pass probabilities (4,806 of 8,000 live "
  + "enrollments below 0.5) can rank the instructor's needs-attention roster by likelihood instead of the "
  + "standing rule alone; the coefficients already exist."));
children.push(bullet("Deadline-week markers. ", "The sleep chart's dips line up with each student's own "
  + "midterm and final weeks; marking them explains the pattern in place."));
children.push(bullet("Missing-grade counts. ", "Beside every class average, so the MNAR bias is a number "
  + "on the screen rather than a footnote under it."));
children.push(bullet("Fairer engagement axis. ", "Mean daily clicks replaces raw totals on the scatter."));

// ---------------- appendix ----------------
children.push(h1("Appendix A.  Reproducibility"));
children.push(p("Environment: Python 3.12 with Flask and pandas for the backend; the frontend needs only a "
  + "browser. Run: pip install -r dashboard-recreation/requirements.txt, then python -m backend.app, then "
  + "open http://localhost:5000 (students S0001…, instructors I01…, the college from the landing page). "
  + "The grading unit tests run with python -m unittest tests/test_grades.py (3/3). Every chart in this "
  + "report is re-captured with node phase4/shoot.mjs while the server runs — one white-backed PNG per "
  + "chart canvas — and this document is rebuilt with node phase4/make_docx.mjs. The dashboard reads only "
  + "data/cleaned/ and never the pristine or raw layers."));

// ---------------- document ----------------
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
      heading3: {
        run: { font: "Cambria", size: 22, bold: true, color: INK },
        paragraph: { spacing: { before: 200, after: 100 }, keepNext: true },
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
            new docx.TextRun({ text: "AMS 1910 · Phase 4 · Dashboard visualizations · page ", font: "Cambria", size: 16, color: GREY }),
            new docx.TextRun({ children: [docx.PageNumber.CURRENT], font: "Cambria", size: 16, color: GREY }),
          ],
        })],
      }),
    },
    children,
  }],
});

const buf = await docx.Packer.toBuffer(doc);
fs.writeFileSync(path.join(HERE, "PHASE4_REPORT.docx"), buf);
console.log("PHASE4_REPORT.docx written:", buf.length, "bytes,", figN, "figures,", tabN, "tables");
