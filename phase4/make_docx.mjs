// make_docx.mjs — Phase 4 report: the visualization catalogue.
// Every figure the project supports, grouped by the question it answers,
// each evaluated on chart choice, honesty and readability — plus the live
// dashboard check and the hand-off to the dashboard-design phase.
import * as fs from "fs";
import * as path from "path";
import * as docx from "docx";

const TEAL = "0F6E6E", INK = "1a1a1a", GREY = "666666", LIGHT = "E8F1F1";
const EDA = "charts_phase3";
const SHOTS = "phase4/screenshots";

const S = JSON.parse(fs.readFileSync("data/phase3_summary.json", "utf8"));
const CATALOG_N = fs.readdirSync(EDA).filter((f) => f.endsWith(".png")).length;

// PNG size reader (IHDR)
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

const fig = (dir, name, caption, maxW = 470) => {
  figN += 1;
  const file = path.join(dir, name + ".png");
  const { w, h } = pngSize(file);
  const scale = Math.min(maxW / w, 1);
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
const edaFig = (name, caption) => fig(EDA, name, caption);
const shotFig = (name, caption) => fig(SHOTS, name, caption, 560);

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
    children: [new docx.TextRun({ text: "Phase 4 — The Visualizations", font: "Cambria", size: 52, bold: true, color: INK })],
  }),
  new docx.Paragraph({
    alignment: docx.AlignmentType.CENTER, spacing: { after: 700 },
    children: [new docx.TextRun({ text: "The catalogue of charts our dataset supports — built, evaluated, and ready to become screens",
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
      text: "Every figure is computed by the eda/ package from the cleaned layer and rendered at 300 DPI "
            + "(charts_phase3/); the dashboard demo proves the key charts survive in a working interface. "
            + "Rebuild: python3 -m eda --in data/cleaned --tables data/phase3_tables --charts charts_phase3.",
      font: "Cambria", size: 18, italics: true, color: GREY,
    })],
  }),
  new docx.Paragraph({ children: [new docx.PageBreak()] }),
);

// ---------------- 1. introduction ----------------
children.push(h1("1.  Introduction"));
children.push(p("Phases 2 and 3 gave us a cleaned dataset and a statistical picture of it. Phase 4 turns "
  + "that picture into its visual form — and does it deliberately, before any dashboard design, because a "
  + "screen is only an arrangement of figures. If a figure does not answer a real question for a real "
  + "person, no screen layout can save it; if it does, the dashboard is almost assembly work."));
children.push(p("So this phase produced a catalogue: every visualization our dataset supports, built and "
  + "rendered, grouped by the question it answers rather than by which table it came from. The catalogue "
  + "holds " + CATALOG_N + " figures. Six of them are new in this phase (when students quit, how "
  + "engagement is textured, what deadline overload does, whether the prediction model is calibrated and "
  + "fair). The catalogue ends with a live check — the same charts running inside the team's working "
  + "dashboard demo — and a hand-off table for the next phase, the dashboard design."));
children.push(p("Three rules governed what got into the catalogue. One question per figure: if we cannot "
  + "say in a sentence what question a chart answers, it is decoration and was cut. The statistic must "
  + "match the measurement level: medians and counts for ordinal scales, mean and median together for "
  + "skewed ratio variables, associations labelled as associations. And every figure must be able to name "
  + "the person who uses it — a student, an instructor, or the college."));

// ---------------- 2. catalogue: cleaning ----------------
children.push(h1("2.  Did the cleaning work?"));
children.push(p("These figures exist because every average in the catalogue depends on them. The Phase 3 "
  + "measurement: missing scores are mostly low ones (the staircase), the survivors average +8.65 points "
  + "above the full-data truth, and the device repair changes what the sleep analysis would say. A "
  + "reader who sees only one figure from this project should see the staircase."));
children.push(p("Missingness is stable across terms (47.2–49.4%) and cohorts — no term's average is safe "
  + "from it, which is why the cleaned layer keeps the holes open rather than filling them."));
edaFig("U4_mnar_staircase", "The MNAR staircase: the share of scores missing, bucketed by their TRUE value from the pristine answer key. The lower the true score, the more likely it vanished — the fingerprint of missingness that depends on the value itself.");
edaFig("U4_mnar_inflation", "What the missingness does to the average: the observed mean reads +8.65 points above the full-data truth. We publish the bias instead of imputing it away.");
edaFig("U4_missing_rate_by_term", "Missing scores by term — stable at 47–49%, so no term's figures are cleaner than another's.");
edaFig("E2_corr_before_after", "The sleep-mark correlation with and without the device-A repair. Both are near zero at cohort level, but the 0.027 shift would move any per-student sleep analysis — the repair matters for integrity.");

// ---------------- 3. catalogue: normal ----------------
children.push(h1("3.  What does normal look like?"));
children.push(p("Before calling anything abnormal we need the level. This group is the baseline: entering "
  + "ability, the score distribution, where each student stands today, and the campus engagement texture — "
  + "including the honest finding that streaks do not vary here (the generator logs activity on nearly "
  + "every enrolled day, so a streak chart cannot separate students; the share of active days can)."));
children.push(p("Scores average 64.4 (SD 10.7) on graded work; prior GPA averages 2.69 (SD 0.62); the "
  + "campus logs a median 9 clicks per student-day with a 99th percentile of 32 — the tail the cleaner "
  + "flagged. The live term's standing distribution (median 61.0) is what the student screen will lead with."));
edaFig("B2_score_histogram", "Submission scores, completed terms. The thin low side is partly MNAR — the true distribution is lower than this looks (Section 2).");
edaFig("U8_current_standing_hist", "Current standing on the live term, frozen at week 8: median 61.0, the Phase 2 standing formula. A standing, not a final mark.");
edaFig("U1_prior_gpa_hist", "Incoming prior GPA: median 2.70, roughly symmetric — ability enters the story as a controlled baseline.");
edaFig("U9_streaks", "Engagement texture. Left: longest activity streak per student — degenerate by construction, reported honestly. Right: the share of logged days that were active, which does vary and is the measure the dashboard should use.");

// ---------------- 4. catalogue: drivers ----------------
children.push(h1("4.  What drives outcomes?"));
children.push(p("The project's core bet, tested: do behaviour and background separate the students who pass "
  + "from the ones who fail? Engagement is the strongest behavioral signal — pass-any climbs 74.4% to 98.7% "
  + "across the clicks terciles (Kruskal-Wallis H=5905.8, η²_H=0.20) and the gradient survives inside every "
  + "prior-GPA band. Attendance climbs too, but flatter (84.1% → 95.0%, η²_H=0.021). Ability dominates the "
  + "level: the top prior-GPA tercile passes at 99.9% even at low engagement. Equity has its own figure set: "
  + "the IMD gap is 4.41 pp with Cramér's V = 0.052 — real, and small, and we say both."));
edaFig("C1_attendance_clicks_heatmap", "Pass rate by attendance tercile × clicks tercile: both marginals rise; the top-right cell is the reliable student, the bottom-left the at-risk one.");
edaFig("C2_gpa_clicks_heatmap", "The same grid by prior GPA × clicks. The clicks gradient holds inside every ability band — engagement is not just ability in disguise.");
edaFig("C3_score_drop_outcome_gap", "The score-drop flag on the cleaned layer: the outcome gap collapses to 0.09 pp (p=0.31) — MNAR already deleted the low scores the flag watches for. An honest negative result.");
edaFig("B1_outcome_mix_by_term", "Outcome mix per term: pass 76.5%, distinction 12.5%, fail 9.0%, withdrawn 2.0% — stable across all four completed terms.");
edaFig("B3_module_difficulty_league", "Module difficulty league: BIO205 hardest (mean 56.5), BUS101 easiest (64.7) — a module story, not a department-wide one.");
edaFig("S1_pass_by_department", "Pass-any by department: ART 93.5% down to MTH 86.6%. Kruskal-Wallis confirms differences (p<0.0001) with a small effect size (η²_H=0.008).");
edaFig("S3_pass_by_credit", "Pass rate by module credit weight — no meaningful difference (10/15/20 credits). Another honest null.");
edaFig("D1_pass_rate_by_imd", "Pass-any by IMD band (1 = most deprived): the pooled 8–10 vs 1–3 gap is 4.41 pp (χ²=88.1, p<0.0001, Cramér's V=0.052).");
edaFig("D3_withdrawal_by_imd", "Withdrawal by IMD band: 1.2% in band 1 vs 4.7% in band 10 — deprivation shows up first as leaving, not failing.");
edaFig("D4_difficulty_vs_withdrawal", "Module difficulty vs withdrawal: r = 0.10 across 40 modules — harder modules are not where students quit; the equity gradient is.");

// ---------------- 5. catalogue: timing ----------------
children.push(h1("5.  When do things happen?"));
children.push(p("Support only helps if it lands in the right week, so the catalogue measures the term's "
  + "shape: the deadline wall in week 6, the reading-week dip in engagement (with the one flagged anomaly), "
  + "the sleep cost of deadline weeks, and — new in this phase — when students actually quit. It also "
  + "records two honest nulls: attendance does not decay, and nobody submits late (the latest hand-in "
  + "lands 3 days before its deadline)."));
children.push(p("Withdrawals concentrate at the start (83 in week 3, the first chance to leave) and rise "
  + "again into week 9 (104) — there is no single cliff, but there is a second wave after the midterm. "
  + "Sleep drops 0.38 h in deadline weeks (6.93 → 6.55 h, d=−0.41) and the graded scores in those same "
  + "weeks run 1.55 points lower — the deadline cost shows in both channels, and the effect sizes are "
  + "small enough that we will not dramatize them."));
edaFig("B5_deadline_pressure", "Submissions by due week: the week-6 wall (79,364 hand-ins) and the reading week standing empty.");
edaFig("T4_drop_week", "NEW. When students quit: withdrawals by term week — an early wave from week 3 and a second rise after the midterm. No single cliff, but two windows where support could land.");
edaFig("T2_clicks_weekly", "Campus clicks across the term: the reading-week dip to 4.0 clicks/student-day, with the flagged ART230 anomaly called out (2.7× its own level in the same week).");
edaFig("T1_attendance_decay", "The decay that isn't: attendance is flat at 84.5–84.9% in every taught week. Reported as the honest null it is.");
edaFig("T5_weekday_rhythms", "NEW. Weekday rhythms: sessions only run Monday and Thursday (attendance 84.8% both), clicks peak midweek and fall at the weekend. Another null a real dataset might not have shown.");
edaFig("E1_sleep_timeline", "Cohort weekly sleep with the deadline weeks shaded: the two dips are exactly where midterms and finals land.");
edaFig("E4_deadline_overload", "NEW. Deadline overload: weeks with a big deadline cost 0.38 h of sleep and 1.55 graded-score points against no-deadline weeks. (All courses align their deadlines, so the '1 deadline' group never occurs.)");
edaFig("E3_stress_mood_medians", "Weekly medians for the ordinal scales: stress and mood hold at 3 across the term — the rank test finds the deadline-week shift, the median does not. Both views are shown.");

// ---------------- 6. catalogue: prediction ----------------
children.push(h1("6.  Can we predict — and can we trust the prediction?"));
children.push(p("The prediction model fits, at every week, on the as-of-week constructs and predicts final "
  + "marks. On the held-out term the error narrows from 16.24 marks (week 1) to ~0 (week 12) with the "
  + "uncertainty band covering 95–97% the whole way — the band stays honest. The pass-probability model "
  + "reaches AUC 0.75 at week 1 and 0.997 at week 12."));
children.push(p("Two new figures ask the harder questions. Calibration: binning the week-8 predictions, a "
  + "predicted 60 comes in at about 60 — the mean absolute gap across deciles is 0.92 points, close to the "
  + "diagonal everywhere. Fairness: the model's error is 5.86 marks in deprived bands (1–3), 5.86 in the "
  + "middle, 5.77 in bands 8–10 — the model is equally good for every band, so the equity problem is in "
  + "outcomes, not in prediction quality. Both figures were added in this phase because a dashboard that "
  + "shows a prediction must be able to show it can be trusted."));
children.push(p("On the live term (frozen at week 8): 4,806 of 8,000 enrollments sit below p(pass) = 0.5 — "
  + "the ranking the instructor screen will use. One caveat stays attached: the cleaned layer's MNAR holes "
  + "keep score-so-far conservative, so predicted marks run low; the standing median (61.0) is the fairer "
  + "level number, the probability is the fairer ranking."));
edaFig("C5_backtest_bands", "The week-by-week backtest: MAE and the ±1.96σ band narrow as the term fills in; coverage (green) holds near 96% — the band stays honest at every week.");
edaFig("C5_calibration", "NEW. The reliability diagram: predicted marks in deciles vs the observed mean mark, on a held-out term. Within 0.92 points of the diagonal on average.");
edaFig("C5_fairness", "NEW. The fairness slice: model error and band coverage per IMD band group — equal quality everywhere (MAE 5.8–5.9 marks, coverage ~95%), so the equity gap is in outcomes, not in the model.");

// ---------------- 7. live check ----------------
children.push(h1("7.  The live check: the same charts in a working dashboard"));
children.push(p("A catalogue figure earns nothing until it survives a real interface. The team's dashboard "
  + "demo (a Flask backend over the cleaned CSVs with a Chart.js frontend) already runs the key charts "
  + "live: per-assessment scores against the class, position in the class histogram, the target planner, "
  + "the sleep band, the needs-attention roster. We signed in as a real student and instructor, walked "
  + "every screen, and evaluated each figure on the same three questions (decision, honesty, readability)."));
children.push(p("The verdict: the demo's figures are the right charts for their questions, and several of "
  + "our findings are already built in — the missing-scores note under every class average, absence "
  + "thresholds with exam-eligibility language, ordinal stress/mood as counts. One fix came out of the "
  + "evaluation: the student's weekly-absence chart used a 0–100% axis that made typical bars unreadable, "
  + "now relaxed to a 50% suggested maximum. The evaluation also queued improvements that belong to the "
  + "next phase: deadline-week markers on the sleep chart, a missing-grade count beside every class "
  + "average, and mean daily clicks on the engagement scatter."));

// ---------------- 7.5 the college persona ----------------
children.push(h2("7.5  The college persona"));
children.push(p("The college role is institution-wide, so it opens straight in — no sign-in — and it follows "
  + "the same patterns as the other two: a Flask endpoint per screen, thresholds from the same config file, "
  + "counts beside every rate. The home screen leads with campus tiles (students this term, pass-any rate, "
  + "withdrawal rate, attendance) and alerts computed from the cleaned layer: modules whose fail rate "
  + "crosses the 15% watch line, the equity gap against its 5 pp watch line, and the data-quality note "
  + "(the 48.1% MNAR counter and the flagged ART230 anomaly) so the college reads data quality before "
  + "conclusions."));
children.push(p("The modules screen is the support-targeting surface: all 40 modules with pass-any, fail "
  + "and withdrawal rates, searchable and exportable, with the difficulty league and fail-rate chart "
  + "alongside. The equity screen carries the catalogue's equity findings — the 4.41 pp gap with Cramér's V "
  + "0.052 in the caption, the withdrawal gradient from 1.2% to 4.7% — and the trends screen closes the "
  + "loop with outcome mix per term, attendance, engagement and the drop-week histogram. What stays off "
  + "these screens matches the catalogue rules: no small-cell rates, no p-values, and association figures "
  + "that say association."));
shotFig("16_college_home", "College home: campus tiles and the attention list — module fail-rate watch, the equity gap with its effect size, and the data-quality note.");
shotFig("17_college_modules", "College modules: all 40 modules with outcome rates and mean recorded scores — searchable, sortable, exportable.");
shotFig("19_college_equity", "Equity: the 4.41 pp pass-any gap and the withdrawal gradient by IMD band, with the effect size in the caption.");
shotFig("20_college_trends", "Trends: outcome mix per term, attendance, engagement and the drop-week histogram — the temporal catalogue live.");
shotFig("04_student_course", "Student course page: standing tiles, attendance banner, and the four figures — the tercile findings of Section 4 running live.");
shotFig("05_student_targets", "The target planner: a 70% goal becomes a per-item roadmap — the what-if calculation, computed from weights alone.");
shotFig("07_student_health", "Health & wellbeing: sleep with the 7–9 h band, active minutes against the goal — the wellbeing figures live.");
shotFig("12_instructor_course", "Instructor course page: class distribution, per-assessment mean vs median, workload crunch weeks — six figures serving one decision surface.");
shotFig("14_instructor_needs", "Needs attention: the at-risk roster with reasons and priority — where the prediction layer of Section 6 will rank next.");

// ---------------- 8. limits ----------------
children.push(h1("8.  What the catalogue cannot answer"));
children.push(bullet("Streaks do not separate students. ", "The generator logs activity on nearly every "
  + "enrolled day, so every student's longest streak is a whole term; the share of active days is the "
  + "measure that varies, and the streak figure is kept only as the honest demonstration."));
children.push(bullet("MNAR touches every average. ", "All score-based figures are ~8.65 points optimistic; "
  + "outcome rates are not. Figures that mix both (the module league) say which part to trust."));
children.push(bullet("No hour-of-day, no networks. ", "The schema has daily grain only — morning-vs-night "
  + "owls and social effects have no table to stand on and no figure in this catalogue."));
children.push(bullet("A synthetic world. ", "Flat attendance and zero lateness are by construction; the "
  + "catalogue documents the world it has, not the world it wishes for."));
children.push(bullet("Small cells stay hidden. ", "Any group under 30 students is suppressed on screens — "
  + "the catalogue reports counts beside every rate so the design phase can enforce it."));

// ---------------- 9. hand-off ----------------
children.push(h1("9.  Hand-off to the dashboard-design phase"));
children.push(p("The next phase arranges this catalogue into screens. The mapping below is where each "
  + "question group lands, as a starting position for the design discussion — not a finished layout."));
tbl("From catalogue to screens (starting position for the design phase).",
  ["Question group", "Student screen", "Instructor screen", "College screen"],
  [
    ["Did the cleaning work?", "one-line MNAR counter", "missing counts per item", "data-quality panel"],
    ["What is normal?", "own standing + class histogram", "class distribution", "module league"],
    ["What drives outcomes?", "tercile position", "needs-attention ranking", "equity + department figures"],
    ["When do things happen?", "deadlines + sleep band", "workload wall + attendance", "term-over-term mix"],
    ["Can we trust the prediction?", "prediction band + calibration note", "p(pass) ranking", "fairness slice"],
  ],
  [1900, 2200, 2200, 2460]);
children.push(p("What stays off the screens: p-values and test statistics (they live in the Phase 3 report "
  + "as the defence layer), cells with fewer than 30 students, and any figure whose question we cannot say "
  + "in one sentence. The catalogue is the contract: whatever the dashboard shows must be one of these "
  + "figures, computed by the same code, from the same cleaned layer."));

// ---------------- appendix ----------------
children.push(h1("Appendix A.  Reproducibility"));
children.push(p("Everything renders from one command chain. The pipeline: python3 gen / messy / cleaning "
  + "(seed \"MyCampus\"). The catalogue: python3 -m eda --in data/cleaned --out data/phase3_summary.json "
  + "--tables data/phase3_tables --charts charts_phase3. The dashboard demo: pip install -r "
  + "dashboard-recreation/requirements.txt, then python -m backend.app. The screenshots: node phase4/shoot.mjs. "
  + "This document: node phase4/make_docx.mjs. The p-value self-test passes 7/7 reference checks, and two "
  + "consecutive catalogue runs produce byte-identical JSON."));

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
            new docx.TextRun({ text: "AMS 1910 · Phase 4 · Visualizations · page ", font: "Cambria", size: 16, color: GREY }),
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
