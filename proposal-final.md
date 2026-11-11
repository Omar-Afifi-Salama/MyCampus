<div class="cover">

# AMS 1910: Introduction to Data Science — Project Proposal


# Student Behaviour, Grades, and Data Quality: A Three-Persona Analytics Project on Synthetic Campus Data


**Team members and roles**

| Member | Student ID | Assigned role |
|---|---|---|
| Omar Afifi | 202500344 | Data generation and behaviour laws; prediction analysis; report lead |
| Mohamed Sherif | 202500409 | Data imperfection layer; cleaning and its proof; EDA |
| Doaa Mostafa | 202302673 | Charts and dashboard build; data-quality transparency panel |

**Instructor:** Yahia Tohamy

**Date:** Submission — November 2026

</div>

---

## Abstract

Campus data lives in many separate systems: a learning platform, a gradebook, an attendance log, campus services. No single person can look at all of it at once, so students, teachers and administrators each work blind to half the picture. Our project builds three dashboards — one per persona — over the same analysis engine. We generate the dataset ourselves: 2,000 students, 40 courses and 5 terms of clicks, attendance, grades and diary data, written by our own scripts under stated behaviour laws. A second script then dirties the data in ten realistic ways, and a third cleans it and checks every fix against the true values we kept hidden. The result we aim for: dashboards students trust, instructors act on, and administrators can read at a glance — with every number explainable. The dashboards answer questions such as "How am I doing overall?", "Which courses need attention?", "What is coming up next?", and "Is this dashboard telling the truth about its own data?"

**Keywords:** Academic Dashboard, Learning Analytics, Synthetic Data, Data Cleaning, Data Quality, Student Analytics, Predictive Analytics, Equity Analysis, Data Visualization

---

## 1. Motivation and Objectives

A campus collects lots of data every day. The learning platform logs every click. The lecture-hall door logs everyone who walks in. The exams office stores all grades. Students never see this data in one place. Instructors see grades but not behaviour. The college sees term summaries that hide the messy parts.

So we want to build a system that joins these sources and answers three simple questions. For the student: "Am I on track? What should I do next?" For the instructor: "Which of my students is at risk right now? Which of my quiz questions actually separates good students from weak ones?" For the college: "Are grades changing over time? Do they differ between students from rich and poor backgrounds?"

There is one extra character in this story: the data itself is dirty. Real campus data has gaps, duplicates, wrong units and silent biases. If we ignore that, our charts lie. So data quality is a main part of this project, not a footnote.

Why fake the data? We generate all of it ourselves. The course allows this, and it has two big benefits. First, no privacy problems — there are no real students. Second, and more important: we know the true values, because our generator wrote them. So when our cleaning stage fixes something, we can check the fix against the truth. On real data you can only guess whether you cleaned well. On our data we can prove it.

What we want to achieve by the end of term, in plain terms:

1. A working synthetic campus: 12 table files, about 2,000 students, 40,000 enrolments, 3.4 million daily activity rows.
2. Ten documented defect types in that data, covering our course data-quality taxonomy (missing values in three flavours, outliers, duplicates, label chaos, unit errors, systematic bias, broken references).
3. A cleaning stage with stated rules — and a per-defect report that proves each repair worked.
4. Five student measures (absence rate, running weighted grade, regularity, graded ratio, mean daily clicks) computed as of any chosen week.
5. Week-by-week grade predictions with an honest error band, tested on a term that the model never saw.
6. Three dashboards with the week dial, shareable URLs, and a data-quality panel on screen.
7. A dashboard that is understandable: every prediction shows its uncertainty, and every risk flag carries a written reason.

---

## 2. Intended Users and Use

Three audiences read the same analysis differently:

| Who | Numbers they get | What they need to do with them |
| --- | --- | --- |
| Student | own running grades, own absence, own activity vs course average, own prediction band and risk level, own sleep data if opted in | know where they stand and what to fix next |
| Instructor | per course: at-risk roster with reasons, engagement vs campus norm, per-item difficulty stats | act this week; see which assessment items are weak |
| College | term trends, equity gap, module difficulty vs dropouts, and the data-quality panel | see trends, and see how honest the underlying data is |

There are two privacy rules we set in stone. Instructors never see wellbeing data of their students. The college never sees named students — only aggregates. Prescriptions are rule-based ("attend the next 3 lectures to get under the 25% limit"), so any recommendation can be explained in one sentence. This is a planning and reflection tool — not a surveillance or ranking system.

---

## 3. Scope and Limitations

The student view covers one live term at a time: our generator gives each student 4–5 courses per term. The instructor view covers their own courses in the live term. The college view looks at all 5 terms together. There are no real students anywhere, and nothing here touches degree audits or multi-year transcripts.

We also name our limits now, so we stay honest later. Our findings are about our synthetic world, and we keep effect sizes small so the world stays believable. Missing low scores will stay missing, because filling them in would make the world look better than it is. Predictions bottom out — two students can never be fully separated by a model, so our error bands stop shrinking at some point. And early-week predictions will be wide: the model never peeks ahead, by design.

---

## 4. Data Requirements and Quality Assurance

### 4.1 The tables

We model six record systems: a student registry, the course catalogue with a timetable, a lecture-hall door, an exams office, the learning platform, and an optional sleep-and-mood phone app. That gives twelve table files:

| Dataset (system) | Fields | Data Required Quality | Purpose |
|---|---|---|---|
| **students** — one row per student | ID, name, gender, cohort year, program, IMD band (1–10, home deprivation), region, campus resident?, commute minutes, prior GPA (0–4) | Gender and region written in mixed spellings; a few GPA values above 4.0 (impossible); some cells written as "n/a" or "-"; IMD band missing for many commuting students (on purpose: MAR pattern) | Who the students are; the equity dimension |
| **instructors** — one row per teacher | ID, name, department | Kept clean (small reference table) | Who teaches what |
| **modules** — one row per course | Course code, title, credit points, department | A few garbage cells | Credits for weighted grades |
| **terms** — one row per term | Term ID (2024A … 2026A), name, start and end dates, is-current flag | Kept clean (5 rows) | Anchors all dates and week numbers |
| **course_offerings** — one row per course run per term | Offering ID, module, term, instructor | Kept clean (key table) | Joins what, when, who |
| **enrollments** — one row per student per offering | Enrollment ID, student, offering, registered date, unregistered date, final result (Pass / Distinction / Fail / Withdrawn) | Final result honestly NULL while a term is running; dropouts record a drop date | The outcome table for all analyses |
| **lectures** — one row per scheduled session | Lecture ID, offering, week, date, type (lecture/lab) | Some dates written EU-style (DD/MM/YYYY) | The denominator for attendance |
| **attendance** — one row per student per session | Attendance ID, lecture, student, status (present / late / absent) | A few rows point at lectures that never existed | Absence rates and the 25% rule |
| **assessments** — one row per graded item | Assessment ID, offering, type (3 quizzes, 4 assignments, midterm, final exam), item number, weight %, week due, max score | Weights always sum to 100 by construction | Makes a fair running grade possible |
| **submissions** — one row per hand-in | Submission ID, assessment, student, date, score (0–100) | The main dirty column: low scores go missing much more often (~30% of scores); some 0s and impossible 999s; some EU dates; some conflicting duplicate rows | The modelling column |
| **activity** — one row per student per course per day | Activity ID, offering, student, date, clicks | ~0.4% exact duplicates; ~0.3% garbage cells; bot bursts of 20,000+ clicks per day; one course with an inflated reading week; a few broken references | The engagement stream |
| **wellbeing** — one row per cohort student per day | Student, date, sleep hours, stress (1–5), mood (1–5), active minutes, device (A/B) | Random blank cells; every device-A row reads sleep +0.7h (a silent systematic error); some values in minutes instead of hours; some impossible stress values | Sleep, stress and grades, for the opt-in cohort only |
| **class statistics** (derived) | per course and term: median, mean, spread, terciles | Computed from cleaned data only | Safe class benchmarks for students |

Sizes: 2,000 students, 80 instructors, 40 modules, 200 offerings, ~40,000 enrolments, ~4,400 lectures, ~0.9 M attendance rows, 1,800 graded items, ~360,000 submissions, ~3.4 M daily activity rows, ~300,000 wellbeing rows.

Privacy-wise: all data is synthetic; login passwords are stored as salted SHA-256 hashes; wellbeing data belongs only to the opt-in cohort and is never shown to instructors; no external dataset is used anywhere.

```
students ──< enrollments >── course_offerings >── modules
                               ├─< lectures ──< attendance
                               └─< assessments ──< submissions
 students ──< activity (student × offering × day)
 students ──< wellbeing (student × day, opt-in cohort only)
```

### 4.2 How the messy data is created

We do not damage the data randomly. First a generator builds the complete world from simple behaviour laws. Then a second script breaks the clean copy in ten documented ways, and logs each break.

The behaviour laws are simple: each student has one hidden "diligence" value that drives their prior GPA, how much they click, and how often they attend. The three correlate because they share that driver — but with noise, so they are still different traits. The deprivation band adds a small penalty: nothing at band 1, up to −0.24 GPA points at band 10, with smaller penalties on engagement and attendance. We keep the penalty small on purpose, so the equity gap stays believable. Attendance gets worse with longer commutes. Grades dip in deadline weeks. Sleep drops almost an hour before a big exam. About 2% of students stop attending for two weeks and then drop out, and the drop date is recorded. The live term is frozen at week 8, like a "today", and its final results stay empty because the term is not over — that emptiness is real information, not damage.

Then the ten breaks, one block each:

1. Label chaos — gender and region written in three spellings each (Female / female / F).
2. Impossible values — ~13 students with GPA above 4; some diary stress values of 0 or 6 on a 1–5 scale.
3. Garbage tokens — "" / "n/a" / "-" / "NULL" scattered in ~0.3% of rows.
4. EU dates — DD/MM/YYYY instead of ISO in a small subset of dates.
5. Duplicates — exact duplicate activity rows; conflicting duplicate submissions (same student, same item, different score).
6. Systematic error — every device-A diary row reads sleep +0.7h. Nobody notices unless they compare the two devices.
7. Unit chaos — some sleep values written in minutes, not hours.
8. Missing values — random blanks in the diary; IMD band missing in a pattern tied to commuting (MAR); and in scores, missingness rises as the score drops (MNAR, written as a formula).
9. Outliers — a few 0 and 999 scores; a few students with a 2–3-day burst of 20,000–40,000 clicks per day; one course whose whole reading week is inflated about 8×.
10. Broken references — a few attendance and submission rows pointing at lectures and assessments that do not exist.

Every change is written to a log file: which table, which row, which column, the true value, and the planted value. This log is the answer key for the cleaning stage.

### 4.3 How we clean it, and how we prove it worked

The cleaning script runs ten stages, each matched to a block above:

- **S1. Labels** — cluster spellings case-insensitively; the most common variant wins. (We know fuzzy matching merges *North West* with *South West* — different places — so the rule is identity, not "similar".)
- **S2. Garbage tokens** — "n/a", "-", "NULL" become real NULLs before any parsing. True structural blanks (results not out yet) are counted separately, so nobody inflates the cleaning numbers.
- **S3. Dates** — if a date column shows a value above 12 in the day position, it is DD/MM/YYYY; convert the whole column.
- **S4. Ranges** — GPA above 4 becomes NULL. Stress outside 1–5 becomes NULL. A score of 999 becomes NULL because it is impossible. A score of 0 is kept — a zero is a real thing a student can earn.
- **S5. Duplicates** — exact duplicates: keep the lowest row ID. Conflicting duplicates: if the two scores differ by 5 or less, merge to their mean; otherwise keep the more complete row.
- **S6. Broken references** — rows pointing at missing parents are dropped.
- **S7. Units** — sleep above 24 means the value was written in minutes; divide by 60.
- **S8. The systematic error** — the highlight. We do not know the 0.7h offset; we estimate it by comparing device-A and device-B sleep on the same calendar days, then subtract the estimate from every device-A row. The report will show estimated vs true.
- **S9. Missing values** — diary fields get filled with the student's own nearby-day median; IMD band gets the most common band within the same region. Scores do NOT get filled: they are MNAR (missing because they were low). Filling them would silently make the world look better than it is — so we leave them empty and report the size of that bias instead.
- **S10. Outliers** — a "bot day" must pass two tests: at least 20× the student's own recent median, and at least 2,000 clicks absolute; two such days within a week confirm a burst, and the rows are removed. The reading-week inflation gets flagged but not deleted.

Proof: for every planted problem the answer key knows the truth. Per block we report how many were found, how many were fixed exactly, imputation hit rates, and the estimated vs true systematic offset.

### 4.4 Core metrics (shared by all analyses and dashboards)

1. **Absence %** = 100 × (lectures held − attended) / held, checked against the 25% rule from the 4th held lecture.
2. **Current standing** = running weighted score = sum(score × weight) / sum(weights graded so far), always shown with graded-weight coverage ("based on 45% of the course weight") so nobody confuses it with a final grade.
3. **Regular** study pattern = 1 / (1 + CV) of weekly clicks — 1.0 is perfectly steady, low values mean binge-and-skip.
4. **Course completion** = items done / items due so far.
5. **Mean daily clicks** to date.
6. **Deadlines** = items due in the next 7 and 14 days, with their course weights.

---

## 5. Analysis and Core Measures

We structure the analysis as the five kinds the manual asks for, mapped to our questions Q1–Q5.

**Descriptive.** Outcome mix per term (Pass / Distinction / Fail / Withdrawn), the score distribution over completed terms, attendance rate per term, and each student's current standing with graded-weight coverage. This answers the "how am I doing overall" question (Q1) and gives the college its baseline.

**Diagnostic.** Where the strengths and gaps are (Q1, and the flags feeding Q2): the 3×3 heatmap of attendance tercile × activity tercile with pass rate in each cell — computed again with the students split by prior-GPA tercile, so the claim "clicking matters" is not just "good students do both". Assessment-category breakdowns per course (quizzes vs assignments vs midterm vs final). Two early-warning flags: the 25% absence rule, and a score-drop flag (mean of the last two graded scores more than 5 points below the previous two), with base rates and outcome gaps.

**Predictive.** Q2 in full: at week *w*, we fit ordinary least squares on the as-of-*w* measures (running weighted score, absence %, mean daily clicks, graded ratio, regularity) to predict the final weighted grade. Models train on terms 2024A/2024B/2025A. Term 2025B is never used for fitting — it is the test term. The live term is scored with models that never saw it, and weeks after week 8 are labelled forecast. We report MAE and RMSE per week, a prediction band of ±1.96 × test error, and band coverage (the share of test-term students whose true result falls inside the band; target ≥ 0.90). A small logistic regression gives the chance of passing; risk levels are rule-based — HIGH = some flag AND pass chance under 0.5, MEDIUM = some flag alone, LOW otherwise — so each level is explainable in one sentence.

**Prescriptive.** What to do after a flag fires (Q5): "attend the next 3 lectures to get under the 25% limit", "book office hours before the next deadline", "catch up on week 7 material". No black-box advice: every prescription names the rule that fired and the number that triggered it.

**Comparative.** Where a student stands against the class (Q5): course percentiles, class median and spread per course-term, and the equity analysis (Q3): pass rate per IMD band and the pooled gap between bands 8–10 and bands 1–3 in percentage points — computed three ways (imputed bands, observed bands only, alternate fill) to check the finding survives imputation. Q4 runs through the whole pipeline: the per-defect recovery ledger plus two "what if we were careless" checks — impute the MNAR scores and see how much the outcomes flatter the truth; guess the device offset as 0 and see what the sleep–grades correlation would have been.

---

## 6. Visualization Architecture

Each analytical question maps to a chart:

| Question | Visual |
| --- | --- |
| Q.1 "Where do I stand?" | Course card: running weighted score + graded-weight coverage bar, with the class-average row drawn behind |
| Q.2 "Where are my strengths and gaps?" | Category breakdown bars (quizzes / assignments / midterm / final), per course |
| Q.3 "Will I pass — and how sure are we?" | Prediction band line per week, band narrowing as the term advances |
| Q.4 "What's coming, what should I do?" | Deadline chips per course + notifications feed (one flag = one sentence with an action) |
| Q.5 "How has performance changed, and where are the group gaps?" | Outcome-mix stacked bars per term; equity bars per IMD band; difficulty-vs-dropout scatter |
| Q.6 "Is the dashboard honest about its own data?" | Recovery ledger bars + engagement heatmap for instructors |

Chart types and why we chose them:

1. **Outcome mix (stacked bar per term):** the share of Pass, Distinction, Fail and Withdrawn stacked in one bar per term. Why: a single pass-rate line hides that Fail and Withdrawn move in opposite directions. Audience: college.
2. **Grade histogram:** all scores in 5-point buckets. Why: distributions have shapes no single number shows; it also lets us show the MNAR bias openly, plotting the "with holes" shape beside the true one. Audience: college, instructor.
3. **Behaviour heatmap (3×3):** attendance tercile by activity tercile, coloured by pass rate. Why: two behaviour drivers at once, and the gradient reads at one glance. Audience: all roles.
4. **Prediction band line:** the predicted final mark per week with a shaded band that gets narrower. Why: the narrowing band is the honest way to say "we know more now". Audience: student.
5. **Attendance-lift bar:** pass rate for bottom / middle / top attendance tercile, with the prior-ability caveat in the tooltip. Audience: student, instructor.
6. **Equity bars (horizontal, bands 1–10):** pass rate per IMD band, lowest band on top. Why: bands are ordered, not averaged — one bar per band is the honest encoding. Audience: college.
7. **Difficulty vs dropout scatter:** each dot a module; mean grade on x, drop-out share on y. Why: the folklore question "is the hard course the weed-out?" becomes one picture. Audience: college.
8. **Sleep timeline:** daily sleep with thin markers on exam weeks. Why: the dip near deadlines only shows on a time axis; opt-in students only. Audience: opt-in students.
9. **Recovery ledger bar:** one bar per dirty-data type, length = how completely we fixed it. Why: cleaning becomes a checkable picture instead of a claim. Audience: college.
10. **Engagement heatmap (weeks × courses):** weekly median clicks; a course that leaves the campus rhythm shows as a lighter row. Audience: instructor.
11. **At-risk roster (sorted table):** risk badge plus a mandatory written reason per row. Why: a name without a reason is fear, not analytics. Audience: instructor.

Style rules: one accent colour, plain grids, normal axis labels, no 3-D, no gauges, and every chart caption stating its population ("completed terms only, n ≈ 32,000").

---

## 7. Dashboard Concept and Design

These screenshots come from our prototype, running on synthetic data. The same layout and interactions carry into the final build — the rebuild wires the dashboards to the new analysis output.

The dashboard is a thin layer over one analysis engine, with a view per role. Two privacy rules are fixed by design: instructors never see wellbeing data of their students; the college never sees named students, only aggregates.

The central control is the **week dial**: a slider from week 1 to week 12, above every page. Everything on screen is computed as of that week, and weeks beyond the live week are labelled forecast. Moving the dial from week 3 to week 10 shows nothing but honest information growth.

**Landing:** hashed-password login with three one-click demo accounts (student, instructor, college), inline errors on wrong passwords:

![Login page](images/01-login.png)

**Student — my standing.** KPI cards first (courses, running GPA, assignments done, active alerts), then one card per course: progress counters ("3 of 5 assignments · 2 of 3 quizzes · 17 of 24 lectures"), absence rate next to the 25% rule status, the predicted final with its band and risk badge, written reasons, and upcoming deadline chips:

![Student overview at week 8](images/02-student-week8.png)

Drag the dial back to **week 3** and the band is clearly wider — the model knew less then:

![Student overview at week 3 — wide band](images/03-student-week3.png)

At **week 12** nearly everything is known, so the band is tight:

![Student overview at week 12 — tight band](images/04-student-week12.png)

A "My courses" tab groups the same numbers per course:

![Student courses view](images/05-student-courses.png)

Under the cards sits a notifications feed where every flag becomes one plain sentence with an action ("Your last two graded scores dropped — book office hours before the next deadline"). Opted-in students also get their own sleep diary with exam-week markers.

**Instructor — my offerings.** Per course: enrolled count, success-to-date, attendance, sessions given; then the at-risk roster (at most 10 names, each with risk level and written reasons) and per-item difficulty and discrimination — "this item does not separate strong students from weak ones" becomes an actionable sentence:

![Instructor overview at week 8](images/06-instructor-week8.png)

The assessments tab holds the full item table (N, mean, SD, difficulty, discrimination, late share):

![Instructor assessments](images/07-instructor-assessments.png)

**College — trends.** Week-KPIs as of the dial (enrolments to date, withdrawals, mean running score, absence rate), term trends with the IMD gap in percentage points, equity bars per band, and the alerts summary:

![College trends at week 8](images/12-college-trends.png)

Every screen state is a plain URL (`?term=2026A&week=8&person=…`), so any view can be shared or re-checked — useful in a demo when the professor asks to go back to week 5.

---

## 8. Methodology, Platform, and Deployment

Six phases through the semester:

1. **Dataset design** — freeze the 12-table model, the questions Q1–Q6, metric definitions, and privacy rules.
2. **Data synthesis** — generate the clean world (Python standard library, one seeded random stream), then inject the ten defect blocks and log everything to the answer key.
3. **Cleaning and proof** — run the ten cleaning stages; produce the recovery ledger; quantify the MNAR bias and the device-offset estimate.
4. **EDA and analytics** — compute the five shared measures, run the Q1–Q3 analyses, fit the weekly OLS and logistic models, and test them on the held-out term.
5. **Visualization and dashboard build** — freeze the question-to-chart mapping, build the three dashboards on the prototype skeleton (week dial, hashed login, shareable URLs).
6. **Testing and deployment** — metric checks, then publish the dashboard as a static site (JSON data files + SPA hosting such as GitHub Pages), so it runs on any machine without a backend.

Platform: Python for data work, DuckDB for the big SQL joins, React + Vite for the dashboard, plain CSS, no ML libraries — the models are small enough that plain math is clearer. Everything is seeded and re-runs byte-identically, so any result can be reviewed and reproduced.

---

## 9. Deliverables

1. The three data scripts (generator, imperfection layer, cleaner) — documented and seeded.
2. The clean, messy and cleaned datasets (12 tables each) plus the answer-key log.
3. The recovery ledger report (per-defect proof of cleaning).
4. The EDA results: outcome mixes, behaviour heatmap, flag rates, equity gap, and the week-by-week backtest table.
5. The working dashboard — three personas, week dial, hashed login, shareable URLs, on-screen data-quality panel — deployed as a static site.
6. The project report, final slides, and a recorded demo.

---

## 10. Final Presentation Structure

We present with slides and a live demo combined: slides carry the motivation, method and findings; the demo walks the three personas and the week dial live.

1. The problem — fragmented campus data, and dirty data that makes charts lie.
2. Data architecture — the 12-table model, the ten defects, the answer key.
3. Cleaning proof — the recovery ledger, the device-offset estimate, the MNAR disclosure.
4. Analysis highlights — the behaviour heatmap, prediction bands narrowing week by week, the equity gap.
5. Live demo — login as each persona, drag the week dial from week 3 to week 10, show at-risk reasons and the data-quality panel.
6. Results and limitations — backtest coverage, and the three things we will not claim.
7. Future scope — connecting privatized real data, more prescription rules, instructor-side item editing.

A copy of the slides and a recorded demo will be submitted with the final project.
