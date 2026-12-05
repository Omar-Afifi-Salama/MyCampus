AMS 1910 — INTRODUCTION TO DATA SCIENCE (FALL 2026)
Phase III + IV — Exploratory Data Analysis,
Visualization and the Academic Performance Dashboard
Group 1

| Omar Afifi
 | 202500344
 | Code and dashboard build; helped in both the EDA and the visualizations
 | |
| Mohamed Sherif
 | 202500409
 | Exploratory data analysis
 | |
| Doaa Mostafa
 | 202302673
 | Visualization design
 | |
Instructor: Dr. Yahia Tohamy      |      Submission: 26 November 2026
Project: EDIN Campus Academic Performance Dashboard — a synthetic multi-tier campus dataset (seed &quot;MyCampus&quot;) with provable cleaning, exploratory analysis, and a three-persona dashboard.

# Table of contents
Individual contributions statement	p. 6
Executive summary	p. 6
1.  Methodology and statistical rules	
1.1  Data source and layers	
1.2  Measurement levels drive the statistics	
1.3  Missing data: never imputed, always quantified	
1.4  Tests, effect sizes and multiple comparisons	
2.  Univariate analysis and distributions	
2.1  The missing scores (MNAR)	
3.  Bivariate and comparative analysis	
3.1  Behaviour and outcomes	
3.2  Category and department comparisons	
3.3  Equity: the IMD gradient	
3.4  Module league, contingency tables and the timeliness check	
4.  Temporal workload analysis	
5.  Prediction and calibration	
6.  The dashboard: three personas, their charts	
6.1  The student's charts	
6.2  The health charts	
6.3  The instructor's charts	
6.4  The roster and teaching history	
6.5  The college's charts	
7.  Limitations	

# Figures and tables
<thead>
| <th>Figure
</th><th>Caption
</th><th>Page
</th>|</thead><tbody>
| Fig. 1
 | All recorded percentage scores (n = 280,714): histogram with the Gaussian KDE …
 | p. 8
 | |
| Fig. 2
 | Normal Q-Q plot of the same scores: 200 order statistics against theoretical n…
 | p. 8
 | |
| Fig. 3
 | Incoming prior GPA — roughly symmetric, no cohort-level ability gap to explain…
 | p. 9
 | |
| Fig. 4
 | IMD band frequencies (ordinal): median and mode at 5, with counts rather than …
 | p. 9
 | |
| Fig. 5
 | Current standing on the live term: median 73.2, 0.3% below the pass line — a s…
 | p. 10
 | |
| Fig. 6
 | The MNAR staircase: missing % by true score band, computed against the pristin…
 | p. 10
 | |
| Fig. 7
 | The observed mean (+3.17 points above the full-data truth) versus the truth. W…
 | p. 11
 | |
| Fig. 8
 | Pass-any by attendance tercile × clicks tercile — both marginals rise.
 | p. 12
 | |
| Fig. 9
 | Prior GPA × clicks: the engagement gradient holds inside every ability band.
 | p. 12
 | |
| Fig. 10
 | Scores by assessment category: overlapping boxes — no category is systematical…
 | p. 13
 | |
| Fig. 11
 | Scores by department: ART leads, MTH trails, spreads overlap heavily.
 | p. 13
 | |
| Fig. 12
 | Pearson correlation matrix across assessment-category scores, per enrollment.
 | p. 14
 | |
| Fig. 13
 | Pass-any by IMD band with the pooled gap called out.
 | p. 14
 | |
| Fig. 14
 | Withdrawal by IMD band: the gradient that matters more.
 | p. 15
 | |
| Fig. 15
 | The difficulty league, hardest five against easiest five.
 | p. 15
 | |
| Fig. 16
 | Outcome mix by department as a 100%-normalized stacked bar — the contingency t…
 | p. 16
 | |
| Fig. 17
 | The deadline wall (week 6) and the empty reading week.
 | p. 17
 | |
| Fig. 18
 | Engagement across the term: the reading-week dip, with ART230's flagged spike …
 | p. 17
 | |
| Fig. 19
 | NEW. Withdrawals by term week — two support windows, not one cliff.
 | p. 18
 | |
| Fig. 20
 | The decay that isn't: flat attendance, reported as the honest null.
 | p. 18
 | |
| Fig. 21
 | Weekly sleep with deadline weeks shaded: the dips are where the midterms and f…
 | p. 19
 | |
| Fig. 22
 | Deadline overload: sleep and graded scores by the number of big deadlines in t…
 | p. 19
 | |
| Fig. 23
 | Weekly medians for the ordinal scales — shown as medians, never means.
 | p. 19
 | |
| Fig. 24
 | Validation MAE and the ±1.96σ band narrow as the term fills; coverage holds ne…
 | p. 20
 | |
| Fig. 25
 | The reliability diagram: predicted marks in deciles vs observed means, hugging…
 | p. 20
 | |
| Fig. 26
 | The fairness slice: equal model error in every IMD group.
 | p. 21
 | |
| Fig. 27
 | Your score per assessment vs the class average
 | —
 | |
| Fig. 28
 | Where you stand in the class
 | —
 | |
| Fig. 29
 | Weekly absence rate
 | —
 | |
| Fig. 30
 | Where your course weight stands
 | —
 | |
| Fig. 31
 | The target planner: pick a final mark, get a per-item roadmap
 | —
 | |
| Fig. 32
 | One assessment clicked: the class distribution with your score marked
 | —
 | |
| Fig. 33
 | Sleep hours per night
 | —
 | |
| Fig. 34
 | Active minutes per day
 | —
 | |
| Fig. 35
 | Days at each stress level
 | —
 | |
| Fig. 36
 | Days at each mood level
 | —
 | |
| Fig. 37
 | Class grade distribution with the average marked
 | —
 | |
| Fig. 38
 | Mean vs median per assessment
 | —
 | |
| Fig. 39
 | This semester vs past semesters
 | —
 | |
| Fig. 40
 | Workload: weight due per week
 | —
 | |
| Fig. 41
 | Class attendance by session
 | —
 | |
| Fig. 42
 | Platform clicks vs standing
 | —
 | |
| Fig. 43
 | One assessment clicked: the item's distribution with the mean marked
 | —
 | |
| Fig. 44
 | Average standing and pass rate per semester
 | —
 | |
| Fig. 45
 | Final results per semester
 | —
 | |
| Fig. 46
 | The difficulty league: hardest 5 (red) vs easiest 5 (green)
 | —
 | |
| Fig. 47
 | Fail rate per module, watch line at 15%
 | —
 | |
| Fig. 48
 | One module's score distribution
 | —
 | |
| Fig. 49
 | One module's final results
 | —
 | |
| Fig. 50
 | Pass-any rate by IMD band
 | —
 | |
| Fig. 51
 | Withdrawal rate by IMD band
 | —
 | |
| Fig. 52
 | Outcome mix per term
 | —
 | |
| Fig. 53
 | Attendance per term
 | —
 | |
| Fig. 54
 | Engagement per term
 | —
 | |
| Fig. 55
 | When students quit
 | —
 | |
| Tab. 1
 | Individual contributions to Phase III+IV (per the manual's accountability tabl…
 | p. 5
 | |
| Tab. 2
 | Missing scores by term (share of submission rows with a NULL score).
 | p. 5
 | |
| Tab. 3
 | Deadline pressure by week: submissions due (peak and reading week highlighted)…
 | p. 5
 | |</tbody>

# Individual contributions statement
Table 1. Individual contributions to Phase III+IV (per the manual's accountability table).
<thead>
| <th>Student
</th><th>Role and specific contributions
</th>|</thead><tbody>
| Omar Afifi
 | Shared code and dashboard build: parts of the data pipeline, the Flask/Chart.js application and the report harness. Helped across both the EDA and the visualizations.
 | |
| Mohamed Sherif
 | Exploratory data analysis: distributions and their interpretations, the behaviour-outcome and equity comparisons, the temporal analysis, and the statistical testing layer.
 | |
| Doaa Mostafa
 | Visualization design: chart-type selection, formatting and accessibility, the visual catalogue, and the dashboard walkthrough in Section 6.
 | |</tbody>

# Executive summary
We analyzed a synthetic multi-tier campus dataset (seed &quot;MyCampus&quot;, 12 tables, 5.2 million rows after cleaning) across four completed terms and one live term frozen at week 8, and built the dashboard the analysis points to. Seven findings carry the work:
<ul>- Engagement is the strongest behavioral signal. Pass-any climbs 92.9% → 100.0% across engagement terciles and the gradient survives inside every prior-GPA band (H=7758.6, p&lt;0.0001, η²_H=0.24).- The missing scores are a directed bias, not noise. 15.7% of submission scores are missing, and missingness depends on the value itself: 95.9% of true sub-40 scores vanished vs 0.6% of true 80+. Recorded averages run +3.17 points high. We never fill them.- Prediction works and is honest. Validation error narrows from 16.24 marks (week 1) with the band covering ~94–95% of the term; a predicted 60 comes in at about 60 (mean calibration gap 1.4 points).- The equity gap is real but small. Bands 8–10 pass at 96.7% vs 98.3% for bands 1–3 (1.53 pp, Cramér's V 0.032) — and the model predicts equally well in every band, so the gap is in outcomes.- Deadlines cost sleep and marks. Deadline weeks: −0.38 h sleep (d=−0.41) and −2.0 graded points in the same weeks.- Departments differ, modestly. Pass-any spans 97.3% (MTH) to 97.9% (ART); the effect size is small (η²_H=0.010) and is reported with its size attached.- Honest nulls are kept. Attendance does not decay (84.5–84.9% flat), nobody submits late, labs equal lectures, and the early-warning flag loses its power on the cleaned layer — all reported, none hidden.</ul>
# 1.  Methodology and statistical rules

## 1.1  Data source and layers
Primary source: the cleaned layer (Phase 2 output, twelve tables). The pristine generator output is used exactly twice: as the truth for the missing-score inflation measurement and the missingness staircase. The live term 2026A is frozen at week 8 and is excluded from every outcome-based statistic, reported separately as live counts.

## 1.2  Measurement levels drive the statistics
<ul>- Nominal (gender, program, region, status, device, final_result): counts, percentages, cross-tabs.- Ordinal (IMD band, stress level, mood, due week): median, IQR, mode, frequency distributions — never an arithmetic mean.- Ratio (prior GPA, commute, scores, clicks, sleep, active minutes, weights): mean+SD and median+IQR together, with skewness noted; heavy-tailed variables lead with the median.</ul>
## 1.3  Missing data: never imputed, always quantified
Submission scores are missing by a planted MNAR mechanism (~16% of rows). We do not fill them: any fill would drag the survivors toward the low tail and manufacture success. Section 2.4 quantifies the structure and the +3.17-point inflation instead.

## 1.4  Tests, effect sizes and multiple comparisons
Every claim that drives a decision is tested: chi-square with Cramér's V for categorical pairs, Kruskal-Wallis with η²_H for skewed or ordinal outcomes, Welch's t for large ratio groups, Spearman for monotone association. Eleven named tests run at α=0.05 — about one significant result is expected by chance, so every p-value is read beside its effect size, and the two claims that fail are reported. The p-value machinery is implemented in the project's own code (eda/tests.py) and passes 7/7 reference checks; no black-box library computes our statistics.

# 2.  Univariate analysis and distributions
Every variable is examined in isolation first: its central tendency, spread, skewness and tail behavior, with the statistic chosen by measurement level. The score distribution gets the full treatment the manual asks for — histogram with a KDE curve, a normal Q-Q plot, and boxplot statistics.

![Figure 1](images/image_01.png)

Figure 1. All recorded percentage scores (n = 280,714): histogram with the Gaussian KDE curve. Mean 75.73, median 75.0, SD 11.9, IQR 17 — the left side is thin because true sub-40 scores are almost all missing (the MNAR staircase, Section 2.4). The KDE shows a single main mode near 75–85 with a short left tail.

![Figure 2](images/image_02.png)

Figure 2. Normal Q-Q plot of the same scores: 200 order statistics against theoretical normal quantiles. The tails bend away from the line in both directions — the middle matches a normal distribution while the extremes are heavier than normal, which is the honest shape of a clipped 0–100 score.
People. Prior GPA enters at 2.69 (median 2.70, SD 0.62); the IMD band has median 5 and mode 5 (1 = most deprived); 60.9% of students commute, with a median commute of 33 minutes and a long right tail. The live term's standing distribution (median 73.2) is the number the student screen leads with.

![Figure 3](images/image_03.png)

Figure 3. Incoming prior GPA — roughly symmetric, no cohort-level ability gap to explain away.

![Figure 4](images/image_04.png)

Figure 4. IMD band frequencies (ordinal): median and mode at 5, with counts rather than averages.

![Figure 5](images/image_05.png)

Figure 5. Current standing on the live term: median 73.2, 0.3% below the pass line — a standing, not a final mark.

## 2.1  The missing scores (MNAR)
Joining the cleaned layer to the pristine answer key by submission id gives the missingness structure: 95.88% of true sub-40 scores are missing versus 0.62% of true 80+ scores. That staircase is the fingerprint of MNAR — missingness depends on the value itself — and it is why filling is forbidden. The damage in one number: recorded averages run +3.17 points above the truth.

![Figure 6](images/image_06.png)

Figure 6. The MNAR staircase: missing % by true score band, computed against the pristine answer key.

![Figure 7](images/image_07.png)

Figure 7. The observed mean (+3.17 points above the full-data truth) versus the truth. We publish the bias instead of imputing it away.
Table 2. Missing scores by term (share of submission rows with a NULL score).
<thead>
| <th>Term
</th><th>Rows
</th><th>Missing
</th><th>Missing %
</th>|</thead><tbody>
| 2024A
 | 71353
 | 11197
 | 15.69%
 | |
| 2024B
 | 71229
 | 10958
 | 15.38%
 | |
| 2025A
 | 71263
 | 10883
 | 15.27%
 | |
| 2025B
 | 71332
 | 11188
 | 15.68%
 | |
| 2026A
 | 47650
 | 7887
 | 16.55%
 | |</tbody>
Engagement texture: the campus logs a median 9 clicks per student-day (mean 10.4, 99th percentile 32 — the deadline-night and bot tail the cleaner flagged). One honest degenerate result is kept in the catalogue: longest activity streaks do not separate students in this world (the generator logs activity on nearly every enrolled day), so the share of active days is the measure that varies.

# 3.  Bivariate and comparative analysis

## 3.1  Behaviour and outcomes
The core bet — that warning signs show early — is tested two ways. The attendance × clicks tercile grid: pass-any climbs 94.9% → 99.7% across attendance terciles and 92.9% → 100.0% across clicks terciles (Kruskal-Wallis H=630.9 and H=7758.6, both p&lt;0.0001; effect sizes η²_H=0.021 and 0.24). The prior-GPA grid holds ability constant and the clicks gradient survives it: inside the bottom GPA tercile, pass-any still climbs 92.9% → 100.0%. Prior GPA dominates the level (its own marginals: 93.9% → 99.9%); engagement dominates the gradient.

![Figure 8](images/image_08.png)

Figure 8. Pass-any by attendance tercile × clicks tercile — both marginals rise.

![Figure 9](images/image_09.png)

Figure 9. Prior GPA × clicks: the engagement gradient holds inside every ability band.

## 3.2  Category and department comparisons (the boxplots and the correlation matrix)
Percentage scores are compared across assessment categories and departments as side-by-side Tukey boxplots (whiskers at 1.5×IQR). Category medians sit at 73–77% with overlapping spreads — no category is systematically harsher. Across departments the medians span 74.0–77.0% with ART highest and MTH lowest; the differences are significant (Kruskal-Wallis H=317.7, p&lt;0.0001) with a small effect size (η²_H=0.010), and we report both.

![Figure 10](images/image_10.png)

Figure 10. Scores by assessment category: overlapping boxes — no category is systematically harsher (diamonds mark the means).

![Figure 11](images/image_11.png)

Figure 11. Scores by department: ART leads, MTH trails, spreads overlap heavily.
The correlation matrix across the four assessment-category scores (one row per enrollment with all four graded, n = 22,736) shows Pearson r between 0.594 and 0.612: every category correlates positively with every other (students consistent across formats) without any pair being interchangeable. The manual's diagnostic question — does strong assignment performance predict exam success — reads the assignment/midterm pair (r = 0.61) and the assignment/final pair (r = 0.60): yes, moderately.

![Figure 12](images/image_12.png)

Figure 12. Pearson correlation matrix across assessment-category scores, per enrollment.

## 3.3  Equity: the IMD gradient
Pass-any falls from 98.3% in bands 1–3 to 96.7% in bands 8–10 (1.53 pp; χ²=33.7, p&lt;0.0001, Cramér's V=0.032 — real and weak). Withdrawal runs the other way: 1.19% in band 1 to 4.71% in band 10 — deprivation shows up first as leaving, not failing.

![Figure 13](images/image_13.png)

Figure 13. Pass-any by IMD band with the pooled gap called out.

![Figure 14](images/image_14.png)

Figure 14. Withdrawal by IMD band: the gradient that matters more.

## 3.4  Module league, contingency tables and the timeliness check
The module league spreads from BIO205 (engineered mark 54.6) to BUS101 (72.7); difficulty and withdrawal barely relate (r = 0.09), so a hard module is not where students quit. The contingency tables (module × final result, department × final result, with row percentages) and the 100%-stacked department bar give the same picture in table form.

![Figure 15](images/image_15.png)

Figure 15. The difficulty league, hardest five against easiest five.

![Figure 16](images/image_16.png)

Figure 16. Outcome mix by department as a 100%-normalized stacked bar — the contingency table as a picture.
The timeliness check is an honestly-degenerate result: the late group is empty. Every one of the 280,714 graded submissions lands inside its due window (the latest is 3 days early), so on-time and late groups cannot be compared — reported as a null rather than manufactured into a difference. The only date anomalies ever planted (40 backdated hand-ins) were removed in Phase 2.

# 4.  Temporal workload analysis
The term has a shape: the deadline wall in week 6 (79,364 submissions due), an empty reading week, engagement dipping to 4.0 clicks per student-day in week 7, and sleep dropping 0.38 h in deadline weeks. The workload chart answers the manual's dashboard implication directly — it is already implemented as the student home's 7-day and 14-day deadline alerts.
Table 3. Deadline pressure by week: submissions due (peak and reading week highlighted).
<thead>
| <th>Week
</th><th>Submissions due
</th>|</thead><tbody>
| 2
 | 39,995
 | |
| 3
 | 39,992
 | |
| 5
 | 39,787
 | |
| 6
 | 79,362
 | |
| 8
 | 39,461
 | |
| 9
 | 31,528
 | |
| 11
 | 31,353
 | |
| 12
 | 31,349
 | |</tbody>
The flagged anomaly is preserved, not deleted: ART230 (offering O079, 2024B) runs 2.7× its own weekly click level in the reading week (1,282 planted rows) — the per-offering scan surfaces it because the campus aggregate hides it. Withdrawals arrive in two waves — 83 in week 3 and 104 in week 9 after the midterm — which times the retention outreach. Two honest nulls are kept: attendance does not decay across the term, and no submission is ever late.

![Figure 17](images/image_17.png)

Figure 17. The deadline wall (week 6) and the empty reading week.

![Figure 18](images/image_18.png)

Figure 18. Engagement across the term: the reading-week dip, with ART230's flagged spike called out.

![Figure 19](images/image_19.png)

Figure 19. NEW. Withdrawals by term week — two support windows, not one cliff.

![Figure 20](images/image_20.png)

Figure 20. The decay that isn't: flat attendance, reported as the honest null.
The wellbeing channel: sleep drops 0.38 h in deadline weeks (Welch t=−49.6, d=−0.41) and 0.25 h in the week before; graded scores in deadline weeks run 2.0 points lower. Stress medians hold at 3 but the rank shift is real (rank-biserial 0.199) — the middle holds while the tail hardens.

![Figure 21](images/image_21.png)

Figure 21. Weekly sleep with deadline weeks shaded: the dips are where the midterms and finals land.

![Figure 22](images/image_22.png)

Figure 22. Deadline overload: sleep and graded scores by the number of big deadlines in the week.

![Figure 23](images/image_23.png)

Figure 23. Weekly medians for the ordinal scales — shown as medians, never means.

# 5.  Prediction and calibration
At every week the model fits on as-of-week constructs (attendance, clicks, regularity, score so far, graded ratio) and predicts final marks on a term it never saw. Validation error narrows from 16.24 marks to ~0 across the term; the ±1.96σ band covers ~94–95%; the pass-probability model climbs from AUC 0.80 to 0.99. Two new figures ask the trust questions: calibration (a predicted 60 comes in at about 60; mean absolute gap 1.4 points across deciles) and fairness (model error 4.4 / 4.6 / 5.0 marks across IMD groups — equally accurate everywhere, so the equity gap is in outcomes, not in the model).

![Figure 24](images/image_24.png)

Figure 24. Validation MAE and the ±1.96σ band narrow as the term fills; coverage holds near 96%.

![Figure 25](images/image_25.png)

Figure 25. The reliability diagram: predicted marks in deciles vs observed means, hugging the diagonal.

![Figure 26](images/image_26.png)

Figure 26. The fairness slice: equal model error in every IMD group.
On the live term: 1,120 of 8,000 enrollments sit below p(pass) = 0.5 at week 8. The caveat travels with the number: MNAR holes keep score-so-far conservative, so predicted marks run low and the probability ranking is the usable output; the standing median (73.2) is the fairer level number.

# 6.  The dashboard: three personas, their charts
The analysis becomes a working web application: a Flask backend over the cleaned CSVs and a Chart.js frontend with three personas. Every chart in the dashboard is shown here on its own — why that chart type, what it shows in the captured views, and the decision it serves. The college persona is institution-wide and opens without a sign-in; the student and instructor sign in by ID. All thresholds (60% risk line, 20%/25% absence, 7–9 h sleep, 30 active minutes) live in one config file, and every chart carries its own honesty note where it needs one.

## 6.1  The student's charts
The student's decisions are weekly and personal: should I worry about this course, can I still reach my target, am I sleeping enough. The captured student is enrolled in BUS205 Marketing with a standing of 73.0% against a class average of 70.6% — a realistic in-between case, exactly where a dashboard has to be useful.

## Chart 27: Your score per assessment vs the class average

A line for the student over a dashed class-average line, ordered by due week — a line because the question is trajectory across the term, not a one-off ranking. In the captured course the student's quiz 1 (70%) started below the class mean, the midterm (83%) beat it, and assignment 2 (77%) settled just above it: the drift happened early and was recovered. The class average rides along so the score is always read relative to the cohort rather than in isolation. Serves the student's decision to catch a slide while there is still weight left to recover it.

## Chart 28: Where you stand in the class

The class standing distribution as a histogram with the student's position marked by an orange line. A percentile number alone hides the shape of the class: here the student (73.0%) sits just above the mean (70.6%) in the tallest bin, ahead of about 60% of classmates, with the full spread running from ~37% to ~94%. The bins also show the trimmed low tail — few recorded standings below 40 — which is the MNAR footprint visible in the student's own view.

## Chart 29: Weekly absence rate

Bars of missed sessions per week, orange when a week crosses the red line, on a 50% axis (relaxed this phase from 0–100% so typical weeks read clearly). This student is the warning case: 35.7% absent overall and a fully-missed week 6, which is why the red banner above the charts states the consequence — past 25%, the final exam is at risk. The chart answers which weeks were missed, not just how much in total.

## Chart 30: Where your course weight stands

One stacked bar of the course weight: earned (43.8), lost (0) and still-to-come (40.0). The point is proportion — most of this course has not happened yet, so the standing is provisional and very recoverable. A donut was considered and rejected: a single part-to-whole bar reads faster and lines up with the target planner underneath it.

## Chart 31: The target planner: pick a final mark, get a per-item roadmap

Choosing a target (60/70/80/90) computes the average needed on the remaining weight and renders an item-by-item roadmap: the score needed per item, the points it banks, and the running total. In the capture, 70% needs a 66% average on the remaining 40%, and 90% is marked out of reach. It is a pure frontend calculation from the assessment weights, so it responds instantly and cannot disagree with the recorded grades — the honest version of a what-if simulator.

## Chart 32: One assessment clicked: the class distribution with your score marked

Clicking any assessment opens the class distribution for that item with the student's own score marked in orange, plus a verdict that reads the class median. The framing adapts: a low median means the item was hard for everyone and a below-average score is framed against that; a high median frames the same score as a preparation problem. Same data, different sentence — which is the honest way to talk about a grade.

## 6.2  The health charts

## Chart 33: Sleep hours per night

A daily line with a stepped weekly average and the 7–9 h healthy band in orange. The stepped average is the readable layer; the thin daily line stays visible so busy nights are not smoothed away. The captured student averages 6.5 h with 24 of the last 30 nights under the band — a count, not a judgement.

## Chart 34: Active minutes per day

The same construction for movement: daily active minutes against the 30-minute goal, with the weekly average stepping through. 16 of the last 30 days were under the goal — the goal line makes the gap readable without a single aggregate hiding it.

## Chart 35: Days at each stress level

Stress is ordinal 1–5, so the chart is a frequency count per level with the median in the caption — never a mean, because a mean assumes a spacing the scale never declared. The counts also show the tail: how many days sat at 4 or 5, which is where pressure actually shows.

## Chart 36: Days at each mood level

The same treatment for mood (1 = low, 5 = high). Showing stress and mood as twin frequency charts makes their inverse relationship visible without computing a single mean — the two scales move against each other, and the picture says so.

## 6.3  The instructor's charts
The instructor's decisions are about a class and a moment: who needs an email today, which item was too hard, where next term's crunch weeks are. The captured course is COM230 Machine Learning: 275 active students, class average 75.0%, 139 students below that average, 62 at 25%+ absence, 4 withdrawn.

## Chart 37: Class grade distribution with the average marked

The standing histogram of the whole class with the average marked by a vertical line. It is the first honesty check for the instructor: the average (75.0%) plus the spread around it say more than either alone, and the caption counts how many students sit below it (139).

## Chart 38: Mean vs median per assessment

Bars for the mean, a dashed line for the median, per graded item. The gap between the two is the skew detector: when the median sits below the mean, low scores are pulling the tail. The caption suggests re-teaching when the median falls below 60%.

## Chart 39: This semester vs past semesters

The course's average standing per term, with the instructor's own semesters shaded darker than colleagues'. The question is cohort drift: is this semester different, or is the course itself different? Past averages here sit at 74.9–77.2.

## Chart 40: Workload: weight due per week

Bars of assessment weight due each week with crunch weeks (≥30% due) in orange, plus a cumulative line. It answers the planning question — where the term's pressure lands — and doubles as a check on the assessment calendar: the reading week carries none.

## Chart 41: Class attendance by session

Stacked present/late/absent shares per session, with week/month/all tabs. In the captured month, attendance holds near 85% with the late share visible as its own layer — the chart separates the &quot;nearly on time&quot; students from the truly absent ones, which a single attendance rate would blur.

## Chart 42: Platform clicks vs standing

A scatter of total platform clicks against standing with a fitted line and Spearman's ρ = 0.35 in the caption — students who use the platform more tend to score higher — and the caption states plainly that this shows association, not cause. The evaluation notes a refinement: mean daily clicks would be fairer to students with fewer logged days.

## Chart 43: One assessment clicked: the item's distribution with the mean marked

The item's class distribution with full summary statistics in the caption (n, mean, median, SD, range, middle half), the below-50 count, and the non-submitter count. An instructor reads this before deciding whether an item was unfair or the topic needs re-teaching.

## 6.4  The roster and teaching history
Not every decision needs a chart. The roster tiles open searchable lists — everyone, below average, absent 25%+, upcoming items — each row clickable into the per-student view, each list exportable to CSV. The needs-attention page collects the same rows across all of the instructor's current courses with reasons and a priority level; for the captured course that is 275 active students, 139 below the class average, 62 at 25%+ absence, each row carrying its reasons (&quot;standing 69.0%, 29% absent, recent drop in scores&quot;).

## Chart 44: Average standing and pass rate per semester

Two lines over the instructor's terms: average standing and pass rate. The pass-rate line only fills in once a semester's final results are out — the current term's points are present but incomplete, and the chart says so rather than hiding them.

## Chart 45: Final results per semester

Stacked counts of Distinction, Pass, Fail and Withdrawn per semester. Stacked counts, not percentages, so a smaller cohort reads as a smaller bar instead of a fake-looking rate.

## 6.5  The college's charts
The college persona is institution-wide and opens without a sign-in. Its decisions are slower and larger: where support goes, whether the college serves every band, how the campus is changing. Its home screen leads with campus tiles (1,999 students this term, 40 courses, 97.6% pass-any, 2.0% withdrawn, 84.8% attendance) and an attention list computed from thresholds: in the curved world no module clears the 15% fail line (campus fail rate 0.4%), so the list keys off below-50 standings and the equity gap against its 5 pp watch line, and the data-quality note — 15.7% of submission scores missing, the flagged ART230 anomaly preserved on purpose.

## Chart 46: The difficulty league: hardest 5 (red) vs easiest 5 (green)

Mean recorded score per module, hardest at the bottom. The league exists for moderation conversations: BIO205 (71.4) versus BUS101 (79.8) is an 8-point spread, and the chart makes it visible without ranking a whole department. The missing-scores caveat sits in the page footnote, because a module's recorded average runs high when its low scores vanish.

## Chart 47: Fail rate per module, watch line at 15%

Every module's share of Fail results, orange above the watch line. In the curved world no module clears the line — the chart stays in the catalogue and stays honest when empty; the table beside it carries the counts so nobody reacts to a rate computed on a handful of students.

## Chart 48: One module's score distribution

The module's graded scores as a histogram. The low tail is partly MNAR — missing scores are mostly low ones — so the shape reads optimistic, and the page says so.

## Chart 49: One module's final results

The module's outcome mix across all completed terms (Pass, Distinction, Fail, Withdrawn), as counts — a module-level summary the college can compare against the campus mix of 97.6% pass-any.

## Chart 50: Pass-any rate by IMD band

Pass-any per band (1 = most deprived). The pooled gap between bands 8–10 and 1–3 is 1.5 pp (98.3% vs 96.7% in the captured view), and the caption carries the effect size — Cramér's V 0.032, a real but weak association. Both halves, always.

## Chart 51: Withdrawal rate by IMD band

The other half of the equity story: withdrawal climbs from 1.2% in band 1 to 4.7% in band 10. Deprivation shows up first as leaving, not failing — which changes what support should target.

## Chart 52: Outcome mix per term

Stacked Pass / Distinction / Fail / Withdrawn per term. The stability is the finding: 38.1/59.5/0.4/2.0 holds across all completed terms, and the live term is partial by design.

## Chart 53: Attendance per term

Campus attendance per term: flat at 84.7–84.9%. An honest null — the chart stays in the catalogue so the dashboard cannot accidentally invent a trend.

## Chart 54: Engagement per term

Mean clicks per platform record: ~10.5 in completed terms, slightly lower in the live snapshot (partial at week 8).

## Chart 55: When students quit

Withdrawals by term week: an early wave from week 3 (83), a lull, then a rise to 104 in week 9 after the midterm. The shape — not the total — is the message: two windows where retention support could land.

# 7.  Limitations
<ul>- MNAR survivor bias. 15.7% of scores are missing and almost all of them are low; every score average is ~3.2 points optimistic. Outcome rates are unaffected.- Wellbeing opt-in. The diary covers 300 self-selected students; wellbeing findings describe them only.- A synthetic world. Attendance is flat, nobody is late, and streaks do not vary — all by construction. The catalogue documents the world it has.- Big n, small effects. With 32,000 enrollments, p-values flatter everything; effect sizes (Cramér's V 0.052, η²_H 0.008) are the honest sizes and are quoted beside every p.- Live-term predictions. Predicted marks run low because MNAR keeps score-so-far conservative; the p(pass) ranking and the standing median are the fairer outputs.- Late group is empty. The timeliness comparison cannot show a difference because no submission is late; reported as the null it is.</ul>