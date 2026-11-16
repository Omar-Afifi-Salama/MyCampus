# EXTRACTION — everything our 12 tables can answer

**How to read this.** Phase A of the dashboard-first plan: the complete menu of
analyses our data supports, before any curation. Each item lists the question,
the method (with formula where it matters), the tables it needs, the grain it
lives at, the persona it serves, the chart that would carry it, and a status:
**[BUILT]** = `eda.py` already computes it · **[EASY]** = ~1 day stdlib work ·
**[MEDIUM]** = a few days · **[HARD]** = real effort, needs strong justification.

Layers: **L1** single-table value · **L2** two-table joins · **L3** modelling and
creative statistics (the fun layer) · **L0** the honesty list (what the data
*cannot* answer — also part of the report).

Use in the team meeting: mark each row KEEP / CUT / MAYBE. The keepers become
the dashboard's screens; every kept row is one defensible chart.

---

## L1 — Single-table value

### students
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 1 | Who is in the population? (programs, regions, residency, bands) | group counts | cohort | College | stacked bars | [BUILT] (D5) |
| 2 | How able is each cohort entering? | prior GPA distribution | student | College | histogram | [BUILT] (B2 variant) |
| 3 | Does deprivation track commuting? | cross-tab IMD × campus_resident/commute | student | College | 2D table | [EASY] |

### instructors
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 4 | Teaching load per department | offering counts | department | College | bar | [EASY] |

### modules + course_offerings
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 5 | Which departments run the most courses? | group counts | department | College | bar | [EASY] |
| 6 | Credit-weight mix of a typical term | sums per term | term | Student | donut (cut candidate) | [EASY] |

### enrollments
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 7 | Outcome mix per term (Pass/Dist/Fail/Withdrawn) | counts + shares | term | College | stacked bar | [BUILT] (B1) |
| 8 | **When do students quit?** Drop-out week histogram | count of drop weeks 3..10 | enrollment | College, Instructor | bar ("week 6 is the cliff") | [EASY] |
| 9 | How big is the live term? | enrollments to date | term | College | KPI | [BUILT] |

### lectures + attendance
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 10 | Overall + per-term attendance | share of present/late | term | College | KPI/bar | [BUILT] (B4) |
| 11 | Attendance by weekday (do Thursdays die?) | group by weekday | session | Instructor | bar | [EASY] |
| 12 | Late-arrival rate: who strolls in late? | share of status=late | student | Instructor | table | [EASY] |

### assessments + submissions
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 13 | Deadline clustering: how many items land per week? | count by week_due | offering | Student, Instructor | workload bar | [BUILT] (B5) |
| 14 | Score distribution (completed terms) | histogram | submission | College | histogram | [BUILT] (B2) |
| 15 | **How late do students submit?** Lateness rate per item type | share late (>due+2d) | item | Instructor | bar | [EASY] |
| 16 | Lateness rate per student — does it stick? | share late per student | student | Instructor | distribution | [EASY] |

### activity
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 17 | Weekly rhythm of the campus | median clicks by weekday | campus | College | bar | [EASY] |
| 18 | The reading-week dip (honesty slide) | median clicks week 7 vs others | term | College | bar | [EASY] |
| 19 | **Streaks**: consecutive active days per student | run-length on clicks>0 | student | Student | distribution / personal KPI | [EASY] |
| 20 | Engagement level per student (mean daily clicks) | mean | student×course | Student | percentile vs class | [BUILT] (C2 input) |
| 21 | Regularity: steady vs binge study | 1/(1+CV) of weekly clicks | student×course | Student, Instructor | histogram | [BUILT] (construct) |

### wellbeing
| # | Question | Method | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|
| 22 | Sleep over the term, with deadline markers | weekly mean + markers | cohort | Student | line + vlines | [BUILT] (E1) |
| 23 | Stress/mood medians by week (ordinal → median!) | weekly medians | cohort | Student | line | [BUILT] (E3) |
| 24 | Device honesty check: A vs B means | matched-day means | cohort | College (quality) | callout | [BUILT] (S8 proof) |

---

## L2 — Join value

| # | Question | Method | Tables | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|---|
| 25 | Does attendance relate to passing? | pass rate by attendance tercile | attendance+enrollments | enrollment | Student, Instructor | bar | [BUILT] (C1) |
| 26 | Does engagement relate to passing? | pass rate by clicks tercile | activity+enrollments | enrollment | Student, Instructor | bar | [BUILT] (C1) |
| 27 | **Beyond prior ability**: the same terciles inside prior-GPA bands | 3×3×3 stratification | +students | enrollment | College | heatmap | [BUILT] (C2) |
| 28 | Outcome mix per module | group outcomes by module | enrollments+offerings+modules | module | College | stacked bar | [BUILT] (B3 variant) |
| 29 | Module difficulty vs withdrawal ("weed-out?") | scatter + fit | B3 + dropouts per module | module | College | scatter | [BUILT] (D4) |
| 30 | **Equity**: pass rate per IMD band; pooled gap | group rates; gap = bands 8-10 − 1-3 | students+enrollments | band | College | bar | [BUILT] (D1/D2) |
| 31 | Withdrawal rate per band (equity's other half) | group rates | same | band | College | bar | [BUILT] (D3) |
| 32 | Sleep and grades (after device repair) | corr per student-term | wellbeing+enrollments | student-term | Student, College | scatter/callout | [BUILT] (E2) |
| 33 | Do flags fire early enough to matter? | flag rate + outcome gap | constructs+enrollments | enrollment | Instructor | table | [BUILT] (C3/C4) |
| 34 | Class benchmarks: median/mean/IQR per course | group stats | submissions | course-term | Student | table row | [EASY] |
| 35 | **Assessment quality**: difficulty (mean/100) + discrimination (r(item, total−item)) per item | item stats | assessments+submissions | item | Instructor | table + scatter | [EASY] (CITC exists in the pipeline) |
| 36 | Workload windows: items due in the next 7/14 days, with weights | count + weight sum | assessments | student×week | Student | chips/KPI | [EASY] |
| 37 | At-risk roster: flags + p(pass) sorted | rule-based ranking | constructs+predictions | student×offering | Instructor | sorted table | [BUILT] |

---

## L3 — Modelling and creative statistics (the layer you asked for)

| # | Idea | Method (formula) | Tables | Grain | Persona | Chart | Status |
|---|---|---|---|---|---|---|---|
| 38 | **Week-by-week grade prediction** | OLS on 5 as-of-week constructs → final mark; band ±1.96σ; coverage on held-out term 2025B | constructs+enrollments | enrollment×week | Student | narrowing band line | [BUILT] (C5) |
| 39 | **Pass probability + risk levels** | logistic regression (IRLS) on same features; HIGH = flag AND p<0.5 | same | enrollment×week | Student, Instructor | badge + roster | [BUILT] (C5) |
| 40 | **"What if I attend?" simulator** | re-use the fitted OLS: set absence% to the post-attendance value, keep everything else fixed, report Δ predicted mark. One formula, zero new modelling | predictions | student×week | Student | before/after bar ("+4.2 if you attend the next 3") | [MEDIUM] — demo gold |
| 41 | **Multiple regression with controls** — the grown-up version of #27 | OLS: final_mark ~ attendance% + mean_clicks + prior_gpa + IMD; report coefficients + R². "One more tercile of attendance ≈ +β marks, holding ability fixed" | constructs+students | enrollment | College | coefficient table | [MEDIUM] |
| 42 | **Partial correlation** — engagement vs grades after removing ability | r_adj = (r_xy − r_xz·r_yz)/√((1−r_xz²)(1−r_yz²)) | activity+students+enrollments | enrollment | College | two bars (raw vs adjusted) | [EASY] |
| 43 | **Withdrawal prediction** — the other outcome | logistic: will this student drop by week w? (early clicks/absence as features); hazard curve: drop rate per week among still-enrolled | activity+attendance+enrollments | enrollment×week | Instructor | hazard line ("week 6 is the cliff") | [MEDIUM] — pairs with #8 |
| 44 | **Flag quality audit** — are our warnings any good? | confusion matrix of each flag vs final outcome: precision, recall, false-alarm rate | constructs+enrollments | enrollment | Instructor, College | small table | [EASY] — great defense slide |
| 45 | **Calibration check** — does 70% actually mean 70%? | bin predicted p into deciles; observed pass rate per bin | predictions+enrollments | enrollment | College | reliability diagram | [MEDIUM] — very "data science" |
| 46 | **Student archetypes** — clustering | k-means (pure Python, k=3–4, seeded) on [attendance%, mean clicks, regularity]; name the clusters (Grinder / Crammer / Ghost); outcome rate per archetype | constructs | enrollment | Instructor, College | 2D scatter coloured + table | [MEDIUM] — creative, demo gold |
| 47 | **Recovery arcs** — do flagged students come back? | of students flagged at week w, share who un-flag by w+2 and their outcome vs those who don't | constructs | enrollment | Instructor | small table ("early flags that mattered") | [MEDIUM] |
| 48 | **Deadline overload** — does a 3-deadline week hurt? | per student-week: count of items due; compare scores (and sleep) in overloaded vs normal weeks | assessments+submissions+wellbeing | student×week | College | paired bar | [MEDIUM] — pairs with the sleep dip |
| 49 | **Within-student sleep effect** (the clever one) | for each student, centre their sleep and their weekly scores; correlate the *deviations*. This removes all between-student confounding (ability, habits) by design | wellbeing+submissions | student | College | distribution of per-student correlations | [MEDIUM] — data is thin (≈9 items/term): aggregate to 2-week bins and say so |
| 50 | **Score penalty of deadlines** (regression with dummies) | OLS: score ~ ability + affinity + is_deadline_week + is_post_reading_week; the dummies' coefficients are the dips we planted, recovered from data | submissions+assessments+students | submission | College | coefficient table ("we recovered our own planted −5") | [MEDIUM] — lovely full-circle story |
| 51 | **Cohort/program effects** | outcome rates by program and cohort year (with counts, so nobody over-reads small cells) | students+enrollments | program×cohort | College | grouped bar | [EASY] |
| 52 | **Prediction fairness slice** | MAE/coverage per IMD band — is the model equally good for everyone? | predictions+students | band | College | small table | [MEDIUM] — pairs with equity; strong ethics story |
| 53 | **Morning vs night owls** | — | activity | — | — | — | **CUT: we only have daily grain, no hour-of-day.** Honest entry: the schema cannot support it |

---

## L0 — What this data cannot answer (say it in the report)

1. **Causation.** Everything above is association or prediction. Our strongest
   causal-ish move is the *within-student* pairing (#49) and planted-effect
   recovery (#50) — and even those we phrase carefully.
2. **Real-world transfer.** The world is synthetic and calibrated small; findings
   are "in our world" statements.
3. **Hour-of-day behaviour, social networks, library/cafeteria data.** No tables
   → no claims. (#53 is the honest tombstone.)
4. **Small-cell danger.** Any group with n < 30 gets suppressed in the dashboard
   rather than displayed.

---

## Shortlist for the team meeting (my recommendation)

**Core dashboard keepers (the dashboard is hollow without them):**
#1, #7, #10, #13, #14, #17, #20, #21, #25, #26, #27, #28, #30, #33,
#34, #35, #36, #37, #38, #39, #44.

**Creative demo gold (pick 3–4 for the presentation):**
#40 (what-if simulator), #46 (student archetypes), #43 (withdrawal cliff),
#50 (we recovered our own planted dips), #45 (calibration), #52 (prediction fairness).

**Cheap wins if time allows:** #8, #11, #15, #19, #42, #51.

**Cuts to make proudly:** #53, any chart that only answers "interesting" and not
"so what for this persona".

---
*After the team meeting: mark every row KEEP/CUT, then Phase B (dashboard
design) works from the keepers only.*
