// make_docx.mjs — Phase 4 report: the dashboard, its evaluation, and the changes.
// Reads the screenshots in phase4/screenshots/ (produced by shoot.mjs).
import * as fs from "fs";
import * as path from "path";
import * as docx from "docx";

const TEAL = "0F6E6E", INK = "1a1a1a", GREY = "666666", LIGHT = "E8F1F1";
const SHOTS = "phase4/screenshots";

// PNG size reader (IHDR: width/height at bytes 16..24)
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

// screenshot -> scaled ImageRun + numbered caption
const shotFig = (name, caption, maxW = 600, maxH = 640) => {
  figN += 1;
  const file = path.join(SHOTS, name + ".png");
  const { w, h } = pngSize(file);
  const scale = Math.min(maxW / w, maxH / h, 1);
  children.push(new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { before: 120, after: 40 },
    children: [new docx.ImageRun({
      type: "png", data: fs.readFileSync(file),
      transformation: { width: Math.round(w * scale), height: Math.round(h * scale) },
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
    children: [new docx.TextRun({ text: "Phase 4 — The Dashboard", font: "Cambria", size: 52, bold: true, color: INK })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 700 },
    children: [new docx.TextRun({ text: "Turning the analysis into screens — what we built, what we evaluated, what we changed",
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
      text: "The dashboard reads the cleaned layer from Phase 2 (twelve CSVs) directly; every threshold lives "
            + "in one configuration file, and the evaluation harness (phase4/shoot.mjs) re-captures all "
            + "fifteen views in this report in one command.",
      font: "Cambria", size: 18, italics: true, color: GREY,
    })],
  }),
  new docx.Paragraph({ children: [new docx.PageBreak()] }),
);

// ---------------- 1. introduction ----------------
children.push(h1("1.  Introduction"));
children.push(p("Phases 2 and 3 produced a cleaned twelve-table dataset and a statistical picture of it. "
  + "Phase 4 is where that work becomes something a person can use: an interactive dashboard with a login, "
  + "two working personas — student and instructor — and a set of screens that answer real questions "
  + "(\"should I worry this week?\", \"who needs an email today?\") rather than decorate a page."));
children.push(p("We started from a stage-1 demo built by one teammate (the dashboard-recreation folder): "
  + "a Flask backend that reads the cleaned CSVs and a Chart.js frontend with student and instructor views. "
  + "This report does three things. First, it explains what the dashboard is and how it works. Second, it "
  + "evaluates every visualization in that demo — each figure judged on whether it answers a decision, "
  + "whether its statistic is honest (measurement levels, missing data), and whether it reads clearly. "
  + "Third, it reports the changes we made from that evaluation, with before-and-after screenshots, and "
  + "states what comes next."));
children.push(p("One rule carried over from Phase 3 shaped the whole build: a screen may only show numbers "
  + "the analysis can defend. Where a figure leans on a finding (the engagement gradient, the sleep dip in "
  + "deadline weeks, the missing-score bias), we say so in the caption — the dashboard never argues with "
  + "the report."));

// ---------------- 2. what the dashboard is ----------------
children.push(h1("2.  What the dashboard is, and how it works"));
children.push(h2("2.1  Architecture in one paragraph"));
children.push(p("The backend is a small Flask application that loads the cleaned CSVs (the Phase 2 output, "
  + "twelve tables, 5.2 million rows in total) with pandas and serves one JSON endpoint per screen. The "
  + "frontend is a single page of vanilla JavaScript: it signs a person in by ID, then renders each view "
  + "and its charts client-side with Chart.js. There is no database and no write path — the dashboard is a "
  + "read-only window onto the cleaned layer, which means it can never disagree with the analysis that "
  + "produced that layer."));
children.push(h2("2.2  The two personas and their decisions"));
children.push(p("The student persona signs in and sees: home (personal alerts — at-risk standing, absence "
  + "warnings, deadlines due within 7 and 14 days), courses (cards per offering with a standing badge), a "
  + "course page (grades so far, per-assessment scores against the class, position in the class histogram, "
  + "weekly absence, weight earned/lost/to-come, and a \"what do I need on the rest\" target planner), a "
  + "health page (sleep, active minutes, stress and mood with plain-language advice), and a status page "
  + "(credits, results so far, full course history)."));
children.push(p("The instructor persona sees: home (headcounts and \"needs your attention\" alerts), courses "
  + "(per-offering cards with at-risk counts), a course page (class distribution, mean vs median per "
  + "assessment, semester-over-semester comparison, workload weight due per week, class attendance by "
  + "session, and platform clicks vs standing), a searchable needs-attention roster with reasons, priority "
  + "and CSV export, a per-student detail page, and a teaching-history page. The college persona is planned "
  + "but not built yet — Section 7 covers what it will show."));
children.push(h2("2.3  Assumptions and thresholds, all in one place"));
children.push(p("The demo states its assumptions instead of hiding them: today is week 8 of the live term "
  + "(2026A); \"due within 7 days\" means this week or next; a blank score on a due item is a missing grade "
  + "(the MNAR holes from Phase 3), while no submission row means the hand-in never happened; a 0 is a real "
  + "grade, never a placeholder. All action thresholds sit in one configuration file: standing below 60% is "
  + "\"at risk\", absence at 20% warns and at 25% threatens final-exam eligibility, healthy sleep is 7–9 h, "
  + "the movement goal is 30 min/day, and the degree is 480 credits over 4 years. The grading arithmetic has "
  + "its own unit tests (3/3 passing), including the rule that ungraded work counts as blank, never as zero."));

// ---------------- 3. evaluation ----------------
children.push(h1("3.  Evaluating the demo's visualizations"));
children.push(p("We signed in as a real student (S0002, one of the 300 wellbeing opt-ins with live courses) "
  + "and as a real instructor (I01), walked every screen, and captured fifteen screenshots with a "
  + "repeatable headless-browser script. Each figure was judged on three questions: does it answer a "
  + "decision this persona actually makes; is its statistic honest (right statistic for the measurement "
  + "level, missing data acknowledged, association never sold as causation); and does it read clearly at a "
  + "glance. The verdicts:"));
tbl("Evaluation of the demo's main figures (verdicts: keep / keep with a note / fix).",
  ["Figure (view)", "What it answers", "Verdict"],
  [
    ["Scores vs class average per assessment (student)", "\"Am I keeping up in this course?\"", "keep — the line vs the dashed class mean is the right chart; the trend verdict compares first vs last item only, which MNAR holes can distort"],
    ["Standing position in the class histogram (student)", "\"Where am I, really?\"", "keep — a histogram with a \"you\" marker beats a percentile number alone; it also shows the MNAR-trimmed low tail"],
    ["Weekly absence rate (student)", "\"Am I near the 25% line?\"", "fix — bars sat in a 0–100% axis while typical values are ~15%, so they read as near-zero; axis relaxed (Section 4)"],
    ["Weight earned / lost / to-come (student)", "\"How much is left to play for?\"", "keep"],
    ["Target planner + roadmap (student)", "\"What must I score to reach 70%?\"", "keep — this is the what-if simulator from the analysis plan, done as a frontend calculation"],
    ["Sleep / active minutes with weekly average + healthy band (student)", "\"Am I sleeping enough?\"", "keep — correct on a ratio scale; deadline-week markers would explain the dips (recommended)"],
    ["Stress / mood as frequency bars (student)", "\"Is the tail hardening?\"", "keep — ordinal levels shown as counts, medians in the caption; never a mean"],
    ["Class grade distribution with average marker (instructor)", "\"How did the class do?\"", "keep — the mean-vs-median skew note is exactly the Phase 3 reading"],
    ["Mean vs median per assessment (instructor)", "\"Was one item too hard?\"", "keep"],
    ["Semester-over-semester average (instructor)", "\"Is this cohort different?\"", "keep — own semesters vs colleagues' shaded differently"],
    ["Workload: weight due per week (instructor)", "\"Where are the crunch weeks?\"", "keep — crunch weeks (≥30% due) highlighted; matches the deadline-pressure finding"],
    ["Class attendance by session (instructor)", "\"Is attendance decaying?\"", "keep — stacked present/late/absent with week/month/all tabs"],
    ["Clicks vs standing scatter (instructor)", "\"Is engagement a warning sign?\"", "keep with a note — Spearman ρ quoted with an 'association, not cause' caption; raw click totals favour students with more logged days, so mean daily clicks would be fairer"],
    ["Needs-attention roster (instructor)", "\"Who do I email first?\"", "keep — reasons, priority, search, CSV export"],
  ],
  [2450, 2350, 3960]);
children.push(p("The overall verdict was positive: thirteen of fourteen figures are the right chart for "
  + "their question, and several analysis findings are already baked in (the missing-scores footnote on "
  + "every class average, the absence thresholds, the ordinal treatment of stress and mood). What the "
  + "evaluation surfaced was one readability fix (the absence axis), two honesty upgrades worth adding "
  + "(deadline-week markers on the sleep chart; a missing-count next to every class average), and one "
  + "missing persona (college) — deferred while its owner finishes the work."));

// ---------------- 4. changes we made ----------------
children.push(h1("4.  Changes we made, and why"));
children.push(p("The evaluation produced one immediate fix, applied to the frontend: the student's weekly "
  + "absence chart asked Chart.js for a 0–100% axis because 100% absence is theoretically possible — but "
  + "for a typical student (absence around 14–20%) the bars collapsed into the floor of the plot and the "
  + "chart carried no information. The axis now uses a suggested maximum of 50%: typical students get "
  + "readable bars, and a genuinely heavy absentee's chart still scales itself up (the warning banner "
  + "above the figure carries the action message either way). Figure 1 shows the corrected chart for a "
  + "student who is genuinely absent often — the case the chart must not hide."));
children.push(p("We also built the evaluation harness itself as a deliverable: phase4/shoot.mjs drives a "
  + "headless browser through both personas — signing in, opening every view, clicking the target planner "
  + "and the item histograms — and captures the fifteen screenshots used in this report in one command. "
  + "Re-running it after any change produces the same views again, which is how we checked the axis fix; "
  + "it is the dashboard equivalent of the pipeline's double-run determinism check."));
children.push(p("Two honesty upgrades identified by the evaluation are specified but deliberately not "
  + "applied yet, because the files they touch are being worked on by their owner right now: deadline-week "
  + "markers on the student sleep chart (the Phase 3 finding that sleep drops 0.38 h in deadline weeks — "
  + "the chart shows the dips but not their cause), and a missing-grade count next to each class average "
  + "(\"of 210 hand-ins, 97 scores are missing, mostly low ones\") to turn the MNAR footnote into a number. "
  + "Both are one-line backend additions plus a caption change; Section 7 lists them with the rest."));

// ---------------- 5. walkthrough with screenshots ----------------
children.push(h1("5.  The screens, with screenshots"));
children.push(h2("5.1  Student persona"));
children.push(p("The landing page offers the three roles; signing in with a student ID opens the home page. "
  + "The home screen leads with alerts, not charts — standing below the safe line, absence near the "
  + "exam-eligibility line, and deadlines due this week or next — because that is the decision a student "
  + "makes on a Tuesday night. Quick stats sit beside it."));
shotFig("01_landing", "Role selection: student, instructor, college (college view is planned, not yet built).");
shotFig("02_student_home", "Student home: alerts first (at-risk standing, absence, deadlines), quick stats beside them. Week 8 of the live term.");
shotFig("03_student_courses", "My courses: one card per offering, current term first, with a standing badge or final result.");
children.push(h2("5.2  The course page — the analysis at work"));
children.push(p("The course page is where Phases 2 and 3 become visible. The grades-so-far tile is the "
  + "Phase 2 current-standing formula (sum of score × weight over graded items); Figure 1 of the page is "
  + "the student's scores against the class average; Figure 2 places the standing inside the class "
  + "histogram; Figure 3 tracks absence against the 20%/25% thresholds; Figure 4 shows the weight "
  + "arithmetic; and the target planner turns a goal into a per-item roadmap. The missing-scores note sits "
  + "under the figures — the Phase 3 MNAR policy, stated where the averages it affects appear."));
shotFig("04_student_course", "Course page, full view: standing tiles, attendance warning banner, the four figures, and the target planner (a genuinely absent-heavy student — the chart the absence axis must not hide).");
shotFig("05_student_targets", "The target planner: choosing \"70% final\" produces a per-item roadmap — 75% needed on average over the remaining weight, item by item, with already-secured points shown.");
shotFig("06_student_item", "One assessment clicked: the class distribution with the student's own score marked, and a verdict that compares the item against the class median.");
children.push(h2("5.3  Health & wellbeing and status"));
children.push(p("The health page is opt-in data (300 of 2,000 students) and says so. Sleep and active "
  + "minutes are shown as daily series with a stepped weekly average and the goal band; stress and mood "
  + "are shown as counts per level with medians — ordinal scales treated ordinally. The advice lines are "
  + "plain language and deliberately not medical advice. The status page closes the student persona: "
  + "credit progress toward the 480-credit degree, results so far, and the full course history."));
shotFig("07_student_health", "Health & wellbeing: sleep with the 7–9 h band and stepped weekly average; active minutes against the 30-minute goal; stress and mood as level counts.");
shotFig("08_student_health_90d", "The same page at 90 days: the range tabs rescale all four figures.");
shotFig("09_student_status", "Status: credits completed / in progress / remaining, results so far, and the full course history.");
children.push(h2("5.4  Instructor persona"));
children.push(p("The instructor's home leads with headcounts and alerts; the course page carries the "
  + "analytical weight — class distribution, per-assessment mean vs median, semester comparison, workload "
  + "planning, attendance, and the engagement scatter. The needs-attention roster is the decision surface: "
  + "every student below the risk line, absent often, or missing work, with reasons and a priority, "
  + "searchable and exportable. Clicking a student opens their standing, scores vs class, absence, and "
  + "earlier courses with the same instructor. Teaching history closes the loop with pass rates and "
  + "withdrawal rates per semester."));
shotFig("10_instructor_home", "Instructor home: teaching headcounts and the attention list (grade uploads due, at-risk students, heavy absentees).");
shotFig("11_instructor_courses", "Instructor courses: cards per offering with size, average, and at-risk counts.");
shotFig("12_instructor_course", "Instructor course page, full view: six figures — class distribution, per-assessment mean vs median, semester comparison, workload crunch weeks, attendance by session, and clicks vs standing.");
shotFig("13_instructor_item", "One assessment clicked: class distribution with mean marker and an interpretation that suggests re-teaching when the median sits below 60%.");
shotFig("14_instructor_needs", "Needs attention: the at-risk roster with standing, absence, missing work, reasons, and priority — searchable and exportable to CSV.");
shotFig("15_instructor_history", "Teaching history: average standing and pass rate per semester, final results stacked, and every course taught.");

// ---------------- 6. data honesty ----------------
children.push(h1("6.  Data honesty on the screen"));
children.push(p("The dashboard inherits three honesty rules from the earlier phases and enforces them in "
  + "the interface. First, missing is never zero: ungraded work renders as blank (\"no grade yet\"), and "
  + "the roadmap treats it as weight still to play for — a unit test pins this rule. Second, the MNAR "
  + "holes travel with the averages: every class-average figure carries the note that recorded scores "
  + "skew high because low scores vanish more often (the Phase 3 measurement was +8.65 points). Third, "
  + "association is labelled as association: the clicks-vs-standing scatter quotes its Spearman ρ and "
  + "says in its caption that the pattern does not prove cause. The one place the demo is still too "
  + "quiet is the size of the missingness — a count, not a footnote, is the Phase 5 upgrade (Section 7)."));

// ---------------- 7. next ----------------
children.push(h1("7.  What comes next"));
children.push(bullet("College persona. ", "The third role exists on the landing page but is unbuilt while "
  + "its owner finishes the work. The analysis already specifies its content: outcome mix per term, the "
  + "IMD equity gap with the withdrawal gradient, and the module difficulty league — the college's "
  + "decisions are moderation and support targeting, and those three figures answer them."));
children.push(bullet("Prediction layer. ", "The at-risk roster ranks by current standing only. The Phase 3 "
  + "week-8 model (pass probability, 4,806 of 8,000 live enrollments below 0.5) can rank the same roster "
  + "by likelihood instead of level; the model coefficients already exist in the Phase 3 output."));
children.push(bullet("Deadline-week markers on the sleep chart. ", "The dips are visible; marking the "
  + "weeks explains them (the student's own midterm/final weeks, per the Phase 3 definition)."));
children.push(bullet("Missing-count beside class averages. ", "Turn the MNAR footnote into a number on "
  + "every figure that shows an average of recorded scores."));
children.push(bullet("Fairer engagement axis. ", "Mean daily clicks instead of raw totals on the scatter, "
  + "so students with more logged days are not over-plotted."));

// ---------------- appendix ----------------
children.push(h1("Appendix A.  Reproducibility"));
children.push(p("Environment: Python 3.12 with Flask and pandas for the backend; the frontend needs only a "
  + "browser. Run: pip install -r dashboard-recreation/requirements.txt, then python -m backend.app, then "
  + "open http://localhost:5000 (student IDs S0001…, instructor IDs I01…). The grading unit tests run with "
  + "python -m unittest tests/test_grades.py (3/3). The screenshots in this report are re-captured with "
  + "node phase4/shoot.mjs while the server is running; the report itself is rebuilt with node "
  + "phase4/make_docx.mjs. The dashboard reads only the cleaned layer — data/cleaned/ — and never the "
  + "pristine or raw layers."));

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
            new docx.TextRun({ text: "AMS 1910 · Phase 4 · Dashboard · page ", font: "Cambria", size: 16, color: GREY }),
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
