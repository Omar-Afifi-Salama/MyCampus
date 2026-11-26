// make_docx.mjs — Phase 4 report: the visualizations of the dashboard.
// Scope: ONLY the charts inside the working dashboard (student, instructor,
// college) — each explained on its own terms. Screenshots prove they run.
// No EDA-catalogue figures, no Phase 3 text.
import * as fs from "fs";
import * as path from "path";
import * as docx from "docx";

const TEAL = "0F6E6E", INK = "1a1a1a", GREY = "666666", LIGHT = "E8F1F1";
const SHOTS = "phase4/screenshots";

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

const shotFig = (name, caption, maxW = 560, maxH = 660) => {
  figN += 1;
  const file = path.join(SHOTS, name + ".png");
  const { w, h } = pngSize(file);
  const scale = Math.min(maxW / w, maxH / h, 1);
  children.push(new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { before: 120, after: 40 },
    keepNext: true,
    children: [new docx.ImageRun({
      type: "png", data: fs.readFileSync(file),
      transformation: { width: Math.round(w * scale), height: Math.round(h * scale) },
    })],
  }));
  children.push(new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 180 },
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
    children: [new docx.TextRun({ text: "Every chart in the working dashboard — what it shows, why it looks like that, and the decision it serves",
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
            + "renders with Chart.js. Every chart below is explained on its own terms, with the numbers it "
            + "shows in the captured views. Screenshots were taken with phase4/shoot.mjs.",
      font: "Cambria", size: 18, italics: true, color: GREY,
    })],
  }),
  new docx.Paragraph({ children: [new docx.PageBreak()] }),
);

// ---------------- 1. introduction ----------------
children.push(h1("1.  Introduction"));
children.push(p("Phase 4 is the dashboard: a working web application over the cleaned dataset, with three "
  + "personas — student, instructor and college — and a set of visualizations that answer each persona's "
  + "questions. This report is about those visualizations and nothing else. For every chart in the "
  + "dashboard we say what it shows, why that chart type was chosen, what the numbers are in the captured "
  + "views, and which decision it serves. The screenshots are real captures of the running application, "
  + "taken with a repeatable script (phase4/shoot.mjs)."));
children.push(p("The dashboard itself came from a stage-1 demo by one teammate — a Flask backend that reads "
  + "the twelve cleaned CSVs with pandas, and a single-page Chart.js frontend. Phase 4 completed the "
  + "persona set (the college screens are new), added the missing charts, fixed one visualization fault "
  + "the evaluation surfaced, and wrote this per-chart documentation. Nothing in the dashboard shows a "
  + "number that is not computed from the cleaned layer."));
children.push(p("One rule runs through every chart: the statistic must match the measurement level, and "
  + "honesty notes travel with the data — the missing-scores bias sits under every class average, absence "
  + "thresholds carry the exam-eligibility consequence, and the one association chart says in its caption "
  + "that association is not cause."));

// ---------------- 2. how the dashboard works ----------------
children.push(h1("2.  How the dashboard works"));
children.push(p("Flask serves one JSON endpoint per screen; the frontend signs a person in by ID (students "
  + "S0001…, instructors I01…) and renders charts client-side. The college persona is institution-wide and "
  + "opens without a sign-in. Assumptions are written down rather than hidden: today is week 8 of the live "
  + "term 2026A; a due-week boundary plus a 2-day grace defines lateness; a blank score on a due item is a "
  + "missing grade while no submission row means the hand-in never happened; a 0 is a real grade. All "
  + "action thresholds sit in backend/config.py: standing below 60% is at-risk, absence at 20% warns and "
  + "25% threatens final-exam eligibility, healthy sleep is 7–9 h, the movement goal is 30 min, the degree "
  + "is 480 credits. The grading arithmetic has unit tests (3/3 passing), including the rule that ungraded "
  + "work stays blank and never becomes a zero."));
children.push(p("The three personas and their navigation: the student has Home, Courses, Health & wellbeing "
  + "and Status; the instructor has Home, Courses, Needs attention and Teaching history; the college has "
  + "Home, Modules, Equity and Trends. Screens are captured in Sections 3–5."));

// ---------------- 3. student visualizations ----------------
children.push(h1("3.  Student visualizations"));
children.push(p("The student's decisions are weekly and personal: should I worry about this course, can I "
  + "still reach my target, am I sleeping enough. Every chart is built from the student's own rows plus "
  + "the class aggregates of the offerings they are enrolled in."));
shotFig("02_student_home", "Student home: alerts first, quick stats beside them. Week 8 of the live term.");
children.push(h2("3.1  Home — alerts before charts"));
children.push(p("The home screen is deliberately chart-free. It opens with alerts sorted by severity: this "
  + "captured student (Karim) stands below the 60% safe line in three courses, has missed 36% of sessions "
  + "in two of them, and has an assignment due in week 9 in each course. The decision it serves is "
  + "\"what do I act on tonight\" — the answer is a triage list, and a chart would slow that down. The "
  + "quick-stats panel carries completed credits (235), prior GPA (2.73) and the four courses in progress."));
children.push(h2("3.2  Courses page — the course cards"));
shotFig("03_student_courses", "My courses: one card per offering, current term first, standing badge on each. Current-term badges turn red below 60%.");
children.push(p("Each card shows the course, term, and either the standing so far (with a red badge below "
  + "60%) or the final result for finished terms. The choice to badge by standing rather than grade is "
  + "deliberate: in the live term there is no final result yet, and the standing is the honest number the "
  + "student can still move."));
children.push(h2("3.3  Course page — four charts and a planner"));
shotFig("04_student_course", "The course page, full view: four tiles, the attendance warning banner, and the four figures. Captured for a genuinely absent-heavy student so the warning banner is visible.");
children.push(p("Chart 1 — scores per assessment against the class average: a line for the student over a "
  + "dashed class-average line, ordered by due week. A line, because the question is trajectory across the "
  + "term; the class average rides along so the student reads their own score relative to the cohort, not "
  + "in isolation. In the captured course the student's last graded item (60%) sits above the class mean "
  + "(59.3%)."));
children.push(p("Chart 2 — where you stand in the class: the class standing distribution as a histogram "
  + "with the student's standing marked by an orange line. A histogram rather than a percentile number, "
  + "because position without shape hides how unusual the standing is; the caption adds the percentile "
  + "(\"ahead of about 55% of classmates\") and both are read together."));
children.push(p("Chart 3 — weekly absence rate: bars of missed sessions per week, orange above the red "
  + "line. This student missed 35.7% overall — past the 25% exam-eligibility threshold — and the red "
  + "banner above the charts carries that consequence in words. Chart 4 — where the course weight stands: "
  + "a stacked bar of earned (17.9), lost (12.1) and still-to-come (70.0) weight, so the student sees how "
  + "much of the grade is already banked versus still in play."));
children.push(h2("3.4  The target planner — the what-if"));
shotFig("05_student_targets", "The target planner: choosing 70% final produces a per-item roadmap with the score needed on each remaining item.");
children.push(p("The planner answers the question every student actually asks: what do I need on the rest? "
  + "Choosing a target (60/70/80/90) computes the average required over the remaining weight and renders "
  + "an item-by-item roadmap — the score needed per item, the points it banks, and the running course "
  + "total. Out-of-reach targets say so outright (90% final: \"out of reach\" in the capture). It is a "
  + "pure frontend calculation from the weights, so it responds instantly and cannot disagree with the "
  + "recorded grades."));
children.push(h2("3.5  The per-item histogram"));
shotFig("06_student_item", "One assessment clicked: the class distribution for that item with the student's score marked, and a verdict that compares against the class median.");
children.push(p("Clicking any assessment opens the class distribution for that item with the student's own "
  + "score marked in orange, plus a plain-language verdict. The verdict logic reads the class median: if "
  + "the median is low (\"this was hard for everyone\"), a below-average score is framed against the "
  + "class; if the median was high, the same score is framed as a preparation problem. Same data, "
  + "different sentence — the framing is the honest part."));
children.push(h2("3.6  Health & wellbeing"));
shotFig("07_student_health", "Health & wellbeing: sleep and active minutes as daily series with the stepped weekly average, the healthy band, and stress/mood as level counts (30-day view).");
children.push(p("Four charts over the diary (opt-in, 300 students): sleep as a daily line with a stepped "
  + "weekly average and the 7–9 h healthy band; active minutes against the 30-minute goal; and stress and "
  + "mood as counts per level (1–5). The two ordinal scales are shown as frequencies with the median in "
  + "the caption — never a mean — and the advice lines above are generated from the same numbers (this "
  + "student averages 6.5 h, below the band, and 28 active minutes, below the goal). Range tabs rescale "
  + "all four to 30 days, 90 days or all entries."));
shotFig("08_student_health_90d", "The 90-day view: the same four charts rescaled — longer context, same statistics.");
children.push(h2("3.7  Status"));
shotFig("09_student_status", "Status: credit progress toward 480, current term and week, expected graduation with the rule that produced it, results so far, and the full course history.");
children.push(p("Status closes the student persona: a progress bar of completed, in-progress and remaining "
  + "credits toward 480, the results tally, and the full course history. The expected-graduation line "
  + "applies a stated rule (failing more than 3 courses adds a semester, more than 6 adds a year) so the "
  + "number is reproducible rather than motivational."));

// ---------------- 4. instructor visualizations ----------------
children.push(h1("4.  Instructor visualizations"));
children.push(p("The instructor's decisions are about a class and a moment: who is at risk, which item was "
  + "too hard, where the workload crunches, is attendance healthy. The home screen leads with headcounts "
  + "and attention alerts (grade uploads due, at-risk students, heavy absentees); the needs-attention page "
  + "collects the roster with reasons, priority and CSV export; the teaching-history page closes the loop. "
  + "The course page carries the analytical charts:"));
shotFig("12_instructor_course", "Instructor course page, full view: six figures for one offering (275 students, Machine Learning, week 8).");
children.push(p("Chart 1 — class grade distribution with the average marked. The histogram is the first "
  + "honesty check: with the mean at 61.2 and a long low tail, the shape says more than the average. "
  + "Chart 2 — mean vs median per assessment: bars for the mean, a dashed line for the median, so a "
  + "skewed item shows itself as a gap between the two; the caption suggests re-teaching when the median "
  + "sits below 60%."));
children.push(p("Chart 3 — this semester's average against past semesters of the same course, with the "
  + "instructor's own semesters shaded darker than colleagues'. Chart 4 — workload: weight due per week "
  + "with crunch weeks (≥30% due) in orange and a cumulative line, so an instructor planning next term's "
  + "calendar sees the pile-ups. Chart 5 — attendance by session, stacked present/late/absent with "
  + "week/month/all tabs (this class: 84.8% present+late overall)."));
children.push(p("Chart 6 — platform clicks vs standing: a scatter with a fitted line and Spearman's ρ in "
  + "the caption (ρ = 0.35 in this class — students who use the platform more tend to score higher), and "
  + "the caption states that this shows association, not cause. Click totals are used as recorded; the "
  + "evaluation notes that mean daily clicks would be fairer to students with fewer logged days."));
children.push(p("The roster tiles open searchable lists — everyone, below average, absent 25%+, upcoming "
  + "items — each row clickable into the per-student page, each list exportable. The per-student view "
  + "repeats the standing, scores vs class, absence and earlier courses with the same instructor."));
shotFig("13_instructor_item", "One assessment clicked: the item's class distribution with mean marker, the full summary statistics (n, mean, median, SD, range, middle half), the below-50 count, and the non-submitters.");
shotFig("14_instructor_needs", "Needs attention: the roster of students below the risk line, absent often, missing work, or dropping — with reasons, priority and CSV export.");
shotFig("15_instructor_history", "Teaching history: average standing and pass rate per semester, final results stacked, and every course taught.");

// ---------------- 5. college visualizations ----------------
children.push(h1("5.  College visualizations"));
children.push(p("The college persona is institution-wide and opens without a sign-in. Its decisions are "
  + "slower and larger: where support goes, whether the college serves every band, how the campus is "
  + "changing. The home screen leads with campus tiles (1,999 students this term, 40 courses, 89.0% "
  + "pass-any, 2.0% withdrawn, 84.8% attendance) and an attention list computed from thresholds: modules "
  + "with a fail rate above 15% (BIO205 18.4%, COM101 17.7%, MTH205 17.0%, BUS205 16.2%), the equity gap "
  + "against its 5 pp watch line, and the standing data-quality note — 48.1% of submission scores are "
  + "missing (mostly low ones), and the flagged ART230 reading-week anomaly is preserved on purpose."));
shotFig("16_college_home", "College home: campus tiles and the attention list, including the standing data-quality note.");
children.push(h2("5.1  Modules"));
shotFig("17_college_modules", "College modules: all 40 modules with pass-any, fail, withdrawal and mean recorded score — searchable and exportable, with the fail-rate chart and the difficulty league beside it.");
children.push(p("Chart 1 — the difficulty league: the five hardest and five easiest modules by mean "
  + "recorded score, red against green. Chart 2 — fail rate per module, with modules above the 15% watch "
  + "line in orange. Both charts carry the missing-scores caveat in the page footnote, because a module's "
  + "recorded average runs high when its low scores vanish. Clicking a module opens its own page: score "
  + "distribution, final-result mix, and the term-over-term trend."));
children.push(h2("5.2  Equity"));
shotFig("19_college_equity", "Equity: pass-any and withdrawal by IMD band, with the pooled gap and Cramér's V stated in the panel.");
children.push(p("Two charts, deliberately paired. Pass-any by band shows the 4.4 pp gap between bands 8–10 "
  + "and 1–3. Withdrawal by band shows the gradient that matters more: 1.2% in band 1 rising to 4.7% in "
  + "band 10 — deprivation shows up first as leaving, not failing. The caption carries both halves of the "
  + "honesty: the association is statistically real and weak (Cramér's V 0.052), and it is association, "
  + "not cause."));
children.push(h2("5.3  Trends"));
shotFig("20_college_trends", "Trends: outcome mix per term, attendance per term, engagement per term, and the drop-week histogram — the college's longitudinal view.");
children.push(p("Four charts over the five terms. Outcome mix is stable (pass-any 88.9–89.2% across "
  + "completed terms); attendance is flat at 84.7–84.9%; engagement per term holds at ~10.4 clicks per "
  + "record with the live term slightly lower (partial at week 8). The drop-week chart is included as "
  + "submitted: withdrawals from week 3, a lull, then a rise to 104 after the midterm."));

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
  + "minutes — all visible in the interface language and all in one config file."));

// ---------------- 7. evaluation summary ----------------
children.push(h1("7.  Evaluation outcome and what changed"));
children.push(p("The evaluation walked every view and judged each chart on decision value, honesty and "
  + "readability. The outcome: one fix applied, everything else kept. The fix — the student's weekly "
  + "absence chart — had a fixed 0–100% axis that made typical bars (~15%) unreadable; it now uses a 50% "
  + "suggested maximum and still scales up for heavy absentees (Figure 3's capture is such a case). The "
  + "screenshot harness (phase4/shoot.mjs) was built to capture every view in one command and re-checked "
  + "the fix."));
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
  + "open http://localhost:5000 (students S0001…, instructors I01…, the college opens from the landing "
  + "page). The grading unit tests run with python -m unittest tests/test_grades.py (3/3). The screenshots "
  + "in this report are re-captured with node phase4/shoot.mjs while the server runs; this document is "
  + "rebuilt with node phase4/make_docx.mjs. The dashboard reads only data/cleaned/ and never the pristine "
  + "or raw layers."));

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
fs.writeFileSync("phase4/PHASE4_REPORT.docx", buf);
console.log("PHASE4_REPORT.docx written:", buf.length, "bytes,", figN, "figures,", tabN, "tables");
