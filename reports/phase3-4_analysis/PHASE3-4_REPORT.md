__AMS 1910 — INTRODUCTION TO DATA SCIENCE \(FALL 2026\)__

__Phase III \+ IV — Exploratory Data Analysis,__

__Visualization and the Academic Performance Dashboard__

__Group 1__

__Omar Afifi__

202500344

Code and dashboard build; helped in both the EDA and the visualizations

__Mohamed Sherif__

202500409

Exploratory data analysis

__Doaa Mostafa__

202302673

Visualization design

Instructor: Dr\. Yahia Tohamy      |      Submission: 26 November 2026

*Project: EDIN Campus Academic Performance Dashboard — a synthetic multi\-tier campus dataset \(seed "MyCampus"\) with provable cleaning, exploratory analysis, and a three\-persona dashboard\.*

# Table of contents

Individual contributions statement	p\. 6

Executive summary	p\. 6

1\.  Methodology and statistical rules	

1\.1  Data source and layers	

1\.2  Measurement levels drive the statistics	

1\.3  Missing data: never imputed, always quantified	

1\.4  Tests, effect sizes and multiple comparisons	

2\.  Univariate analysis and distributions	

2\.1  The missing scores \(MNAR\)	

3\.  Bivariate and comparative analysis	

3\.1  Behaviour and outcomes	

3\.2  Category and department comparisons	

3\.3  Equity: the IMD gradient	

3\.4  Module league, contingency tables and the timeliness check	

4\.  Temporal workload analysis	

5\.  Prediction and calibration	

6\.  The dashboard: three personas, their charts	

6\.1  The student's charts	

6\.2  The health charts	

6\.3  The instructor's charts	

6\.4  The roster and teaching history	

6\.5  The college's charts	

7\.  Limitations	

# Figures and tables

__Figure__

__Caption__

__Page__

Fig\. 1

All recorded percentage scores \(n = 172,648\): histogram with the Gaussian KDE …

p\. 8

Fig\. 2

Normal Q\-Q plot of the same scores: 200 order statistics against theoretical n…

p\. 8

Fig\. 3

Incoming prior GPA — roughly symmetric, no cohort\-level ability gap to explain…

p\. 9

Fig\. 4

IMD band frequencies \(ordinal\): median and mode at 5, with counts rather than …

p\. 9

Fig\. 5

Current standing on the live term: median 61\.0, 2\.0% below the pass line — a s…

p\. 10

Fig\. 6

The MNAR staircase: missing % by true score band, computed against the pristin…

p\. 10

Fig\. 7

The observed mean \(\+8\.65 points above the full\-data truth\) versus the truth\. W…

p\. 11

Fig\. 8

Pass\-any by attendance tercile × clicks tercile — both marginals rise\.

p\. 12

Fig\. 9

Prior GPA × clicks: the engagement gradient holds inside every ability band\.

p\. 12

Fig\. 10

Scores by assessment category: overlapping boxes — no category is systematical…

p\. 13

Fig\. 11

Scores by department: ART leads, MTH trails, spreads overlap heavily\.

p\. 13

Fig\. 12

Pearson correlation matrix across assessment\-category scores, per enrollment\.

p\. 14

Fig\. 13

Pass\-any by IMD band with the pooled gap called out\.

p\. 14

Fig\. 14

Withdrawal by IMD band: the gradient that matters more\.

p\. 15

Fig\. 15

The difficulty league, hardest five against easiest five\.

p\. 15

Fig\. 16

Outcome mix by department as a 100%\-normalized stacked bar — the contingency t…

p\. 16

Fig\. 17

The deadline wall \(week 6\) and the empty reading week\.

p\. 17

Fig\. 18

Engagement across the term: the reading\-week dip, with ART230's flagged spike …

p\. 17

Fig\. 19

NEW\. Withdrawals by term week — two support windows, not one cliff\.

p\. 18

Fig\. 20

The decay that isn't: flat attendance, reported as the honest null\.

p\. 18

Fig\. 21

Weekly sleep with deadline weeks shaded: the dips are where the midterms and f…

p\. 19

Fig\. 22

Deadline overload: sleep and graded scores by the number of big deadlines in t…

p\. 19

Fig\. 23

Weekly medians for the ordinal scales — shown as medians, never means\.

p\. 19

Fig\. 24

Validation MAE and the ±1\.96σ band narrow as the term fills; coverage holds ne…

p\. 20

Fig\. 25

The reliability diagram: predicted marks in deciles vs observed means, hugging…

p\. 20

Fig\. 26

The fairness slice: equal model error in every IMD group\.

p\. 21

Fig\. 27

Your score per assessment vs the class average

—

Fig\. 28

Where you stand in the class

—

Fig\. 29

Weekly absence rate

—

Fig\. 30

Where your course weight stands

—

Fig\. 31

The target planner: pick a final mark, get a per\-item roadmap

—

Fig\. 32

One assessment clicked: the class distribution with your score marked

—

Fig\. 33

Sleep hours per night

—

Fig\. 34

Active minutes per day

—

Fig\. 35

Days at each stress level

—

Fig\. 36

Days at each mood level

—

Fig\. 37

Class grade distribution with the average marked

—

Fig\. 38

Mean vs median per assessment

—

Fig\. 39

This semester vs past semesters

—

Fig\. 40

Workload: weight due per week

—

Fig\. 41

Class attendance by session

—

Fig\. 42

Platform clicks vs standing

—

Fig\. 43

One assessment clicked: the item's distribution with the mean marked

—

Fig\. 44

Average standing and pass rate per semester

—

Fig\. 45

Final results per semester

—

Fig\. 46

The difficulty league: hardest 5 \(red\) vs easiest 5 \(green\)

—

Fig\. 47

Fail rate per module, watch line at 15%

—

Fig\. 48

One module's score distribution

—

Fig\. 49

One module's final results

—

Fig\. 50

Pass\-any rate by IMD band

—

Fig\. 51

Withdrawal rate by IMD band

—

Fig\. 52

Outcome mix per term

—

Fig\. 53

Attendance per term

—

Fig\. 54

Engagement per term

—

Fig\. 55

When students quit

—

Tab\. 1

Individual contributions to Phase III\+IV \(per the manual's accountability tabl…

p\. 6

Tab\. 2

Missing scores by term \(share of submission rows with a NULL score\)\.

p\. 11

Tab\. 3

Deadline pressure by week: submissions due \(peak and reading week highlighted\)…

p\. 16

# Individual contributions statement

*Table 1\. Individual contributions to Phase III\+IV \(per the manual's accountability table\)\.*

__Student__

__Role and specific contributions__

Omar Afifi

Shared code and dashboard build: parts of the data pipeline, the Flask/Chart\.js application and the report harness\. Helped across both the EDA and the visualizations\.

Mohamed Sherif

Exploratory data analysis: distributions and their interpretations, the behaviour\-outcome and equity comparisons, the temporal analysis, and the statistical testing layer\.

Doaa Mostafa

Visualization design: chart\-type selection, formatting and accessibility, the visual catalogue, and the dashboard walkthrough in Section 6\.

# Executive summary

We analyzed a synthetic multi\-tier campus dataset \(seed "MyCampus", 12 tables, 5\.2 million rows after cleaning\) across four completed terms and one live term frozen at week 8, and built the dashboard the analysis points to\. Seven findings carry the work:

- __Engagement is the strongest behavioral signal\. __Pass\-any climbs 74\.4% → 98\.7% across engagement terciles and the gradient survives inside every prior\-GPA band \(H=5905\.8, p<0\.0001, η²\_H=0\.20\)\.
- __The missing scores are a directed bias, not noise\. __48\.1% of submission scores are missing, and missingness depends on the value itself: 96\.8% of true sub\-40 scores vanished vs 0\.8% of true 80\+\. Recorded averages run \+8\.65 points high\. We never fill them\.
- __Prediction works and is honest\. __Validation error narrows from 16\.24 marks \(week 1\) with the band covering 95–97% of the term; a predicted 60 comes in at about 60 \(calibration gap 0\.92 points\)\.
- __The equity gap is real but small\. __Bands 8–10 pass at 85\.9% vs 90\.3% for bands 1–3 \(4\.41 pp, Cramér's V 0\.052\) — and the model predicts equally well in every band, so the gap is in outcomes\.
- __Deadlines cost sleep and marks\. __Deadline weeks: −0\.38 h sleep \(d=−0\.41\) and −1\.55 graded points in the same weeks\.
- __Departments differ, modestly\. __Pass\-any spans 86\.6% \(MTH\) to 93\.5% \(ART\); the effect size is small \(η²\_H=0\.008\) and is reported with its size attached\.
- __Honest nulls are kept\. __Attendance does not decay \(84\.5–84\.9% flat\), nobody submits late, labs equal lectures, and the early\-warning flag loses its power on the cleaned layer — all reported, none hidden\.

# 1\.  Methodology and statistical rules

## 1\.1  Data source and layers

Primary source: the cleaned layer \(Phase 2 output, twelve tables\)\. The pristine generator output is used exactly twice: as the truth for the missing\-score inflation measurement and the missingness staircase\. The live term 2026A is frozen at week 8 and is excluded from every outcome\-based statistic, reported separately as live counts\.

## 1\.2  Measurement levels drive the statistics

- __Nominal __\(gender, program, region, status, device, final\_result\): counts, percentages, cross\-tabs\.
- __Ordinal __\(IMD band, stress level, mood, due week\): median, IQR, mode, frequency distributions — never an arithmetic mean\.
- __Ratio __\(prior GPA, commute, scores, clicks, sleep, active minutes, weights\): mean\+SD and median\+IQR together, with skewness noted; heavy\-tailed variables lead with the median\.

## 1\.3  Missing data: never imputed, always quantified

Submission scores are missing by a planted MNAR mechanism \(~48% of rows\)\. We do not fill them: any fill would drag the survivors toward the low tail and manufacture success\. Section 2\.4 quantifies the structure and the \+8\.65\-point inflation instead\.

## 1\.4  Tests, effect sizes and multiple comparisons

Every claim that drives a decision is tested: chi\-square with Cramér's V for categorical pairs, Kruskal\-Wallis with η²\_H for skewed or ordinal outcomes, Welch's t for large ratio groups, Spearman for monotone association\. Eleven named tests run at α=0\.05 — about one significant result is expected by chance, so every p\-value is read beside its effect size, and the two claims that fail are reported\. The p\-value machinery is implemented in the project's own code \(eda/tests\.py\) and passes 7/7 reference checks; no black\-box library computes our statistics\.

# 2\.  Univariate analysis and distributions

Every variable is examined in isolation first: its central tendency, spread, skewness and tail behavior, with the statistic chosen by measurement level\. The score distribution gets the full treatment the manual asks for — histogram with a KDE curve, a normal Q\-Q plot, and boxplot statistics\.

![](images/image\_01\.png)

*Figure 1\. All recorded percentage scores \(n = 172,648\): histogram with the Gaussian KDE curve\. Mean 64\.31, median 64\.0, SD 10\.5, IQR 14 — the right side is thin because low scores are the ones missing \(Section 2\.4\)\. The KDE shows a single main mode with a small secondary shoulder of weaker scores\.*

![](images/image\_02\.png)

*Figure 2\. Normal Q\-Q plot of the same scores: 200 order statistics against theoretical normal quantiles\. The tails bend away from the line in both directions — the middle matches a normal distribution while the extremes are heavier than normal, which is the honest shape of a clipped 0–100 score\.*

People\. Prior GPA enters at 2\.69 \(median 2\.70, SD 0\.62\); the IMD band has median 5 and mode 5 \(1 = most deprived\); 60\.9% of students commute, with a median commute of 33 minutes and a long right tail\. The live term's standing distribution \(median 61\.0\) is the number the student screen leads with\.

![](images/image\_03\.png)

*Figure 3\. Incoming prior GPA — roughly symmetric, no cohort\-level ability gap to explain away\.*

![](images/image\_04\.png)

*Figure 4\. IMD band frequencies \(ordinal\): median and mode at 5, with counts rather than averages\.*

![](images/image\_05\.png)

*Figure 5\. Current standing on the live term: median 61\.0, 2\.0% below the pass line — a standing, not a final mark\.*

## 2\.1  The missing scores \(MNAR\)

Joining the cleaned layer to the pristine answer key by submission id gives the missingness structure: 96\.8% of true sub\-40 scores are missing versus 0\.84% of true 80\+ scores\. That staircase is the fingerprint of MNAR — missingness depends on the value itself — and it is why filling is forbidden\. The damage in one number: recorded averages run \+8\.65 points above the truth\.

![](images/image\_06\.png)

*Figure 6\. The MNAR staircase: missing % by true score band, computed against the pristine answer key\.*

![](images/image\_07\.png)

*Figure 7\. The observed mean \(\+8\.65 points above the full\-data truth\) versus the truth\. We publish the bias instead of imputing it away\.*

*Table 2\. Missing scores by term \(share of submission rows with a NULL score\)\.*

__Term__

__Rows__

__Missing__

__Missing %__

2024A

71354

34331

48\.11%

2024B

71228

34101

47\.88%

2025A

71265

33857

47\.51%

2025B

71330

34172

47\.91%

2026A

47650

23718

49\.78%

Engagement texture: the campus logs a median 9 clicks per student\-day \(mean 10\.4, 99th percentile 32 — the deadline\-night and bot tail the cleaner flagged\)\. One honest degenerate result is kept in the catalogue: longest activity streaks do not separate students in this world \(the generator logs activity on nearly every enrolled day\), so the share of active days is the measure that varies\.

# 3\.  Bivariate and comparative analysis

## 3\.1  Behaviour and outcomes

The core bet — that warning signs show early — is tested two ways\. The attendance × clicks tercile grid: pass\-any climbs 84\.1% → 95\.0% across attendance terciles and 74\.4% → 98\.7% across clicks terciles \(Kruskal\-Wallis H=630\.9 and H=5905\.8, both p<0\.0001; effect sizes η²\_H=0\.021 and 0\.20\)\. The prior\-GPA grid holds ability constant and the clicks gradient survives it: inside the bottom GPA tercile, pass\-any still climbs 74\.4% → 98\.7%\. Prior GPA dominates the level \(its own marginals: 68\.3% → 99\.9%\); engagement dominates the gradient\.

![](images/image\_08\.png)

*Figure 8\. Pass\-any by attendance tercile × clicks tercile — both marginals rise\.*

![](images/image\_09\.png)

*Figure 9\. Prior GPA × clicks: the engagement gradient holds inside every ability band\.*

## 3\.2  Category and department comparisons \(the boxplots and the correlation matrix\)

Percentage scores are compared across assessment categories and departments as side\-by\-side Tukey boxplots \(whiskers at 1\.5×IQR\)\. Category medians sit at 62–65% with overlapping spreads — no category is systematically harsher\. Across departments the medians span 63\.8–66\.1% with ART highest and MTH lowest; the differences are significant \(Kruskal\-Wallis H=241\.6, p<0\.0001\) with a small effect size \(η²\_H=0\.008\), and we report both\.

![](images/image\_10\.png)

*Figure 10\. Scores by assessment category: overlapping boxes — no category is systematically harsher \(diamonds mark the means\)\.*

![](images/image\_11\.png)

*Figure 11\. Scores by department: ART leads, MTH trails, spreads overlap heavily\.*

The correlation matrix across the four assessment\-category scores \(one row per enrollment with all four graded, n = 9,647\) shows Pearson r between 0\.481 and 0\.511: every category correlates positively with every other \(students consistent across formats\) without any pair being interchangeable\. The manual's diagnostic question — does strong assignment performance predict exam success — reads the assignment/midterm pair \(r = 0\.50\) and the assignment/final pair \(r = 0\.51\): yes, moderately\.

![](images/image\_12\.png)

*Figure 12\. Pearson correlation matrix across assessment\-category scores, per enrollment\.*

## 3\.3  Equity: the IMD gradient

Pass\-any falls from 90\.3% in bands 1–3 to 85\.9% in bands 8–10 \(4\.41 pp; χ²=88\.1, p<0\.0001, Cramér's V=0\.052 — real and weak\)\. Withdrawal runs the other way: 1\.19% in band 1 to 4\.71% in band 10 — deprivation shows up first as leaving, not failing\.

![](images/image\_13\.png)

*Figure 13\. Pass\-any by IMD band with the pooled gap called out\.*

![](images/image\_14\.png)

*Figure 14\. Withdrawal by IMD band: the gradient that matters more\.*

## 3\.4  Module league, contingency tables and the timeliness check

The module league spreads from BIO205 \(mean 56\.5\) to BUS101 \(64\.7\); difficulty and withdrawal barely relate \(r = 0\.10\), so a hard module is not where students quit\. The contingency tables \(module × final result, department × final result, with row percentages\) and the 100%\-stacked department bar give the same picture in table form\.

![](images/image\_15\.png)

*Figure 15\. The difficulty league, hardest five against easiest five\.*

![](images/image\_16\.png)

*Figure 16\. Outcome mix by department as a 100%\-normalized stacked bar — the contingency table as a picture\.*

The timeliness check is an honestly\-degenerate result: the late group is empty\. Every one of the 148,716 graded submissions lands inside its due window \(the latest is 3 days early\), so on\-time and late groups cannot be compared — reported as a null rather than manufactured into a difference\. The only date anomalies ever planted \(40 backdated hand\-ins\) were removed in Phase 2\.

# 4\.  Temporal workload analysis

The term has a shape: the deadline wall in week 6 \(79,364 submissions due\), an empty reading week, engagement dipping to 4\.0 clicks per student\-day in week 7, and sleep dropping 0\.38 h in deadline weeks\. The workload chart answers the manual's dashboard implication directly — it is already implemented as the student home's 7\-day and 14\-day deadline alerts\.

*Table 3\. Deadline pressure by week: submissions due \(peak and reading week highlighted\)\.*

__Week__

__Submissions due__

2

39,996

3

39,992

5

39,790

6

79,364

8

39,462

9

31,527

11

31,350

12

31,346

The flagged anomaly is preserved, not deleted: ART230 \(offering O079, 2024B\) runs 2\.7× its own weekly click level in the reading week \(1,282 planted rows\) — the per\-offering scan surfaces it because the campus aggregate hides it\. Withdrawals arrive in two waves — 83 in week 3 and 104 in week 9 after the midterm — which times the retention outreach\. Two honest nulls are kept: attendance does not decay across the term, and no submission is ever late\.

![](images/image\_17\.png)

*Figure 17\. The deadline wall \(week 6\) and the empty reading week\.*

![](images/image\_18\.png)

*Figure 18\. Engagement across the term: the reading\-week dip, with ART230's flagged spike called out\.*

![](images/image\_19\.png)

*Figure 19\. NEW\. Withdrawals by term week — two support windows, not one cliff\.*

![](images/image\_20\.png)

*Figure 20\. The decay that isn't: flat attendance, reported as the honest null\.*

The wellbeing channel: sleep drops 0\.38 h in deadline weeks \(Welch t=−49\.6, d=−0\.41\) and 0\.25 h in the week before; graded scores in deadline weeks run 1\.55 points lower\. Stress medians hold at 3 but the rank shift is real \(rank\-biserial 0\.199\) — the middle holds while the tail hardens\.

![](images/image\_21\.png)

*Figure 21\. Weekly sleep with deadline weeks shaded: the dips are where the midterms and finals land\.*

![](images/image\_22\.png)

*Figure 22\. Deadline overload: sleep and graded scores by the number of big deadlines in the week\.*

![](images/image\_23\.png)

*Figure 23\. Weekly medians for the ordinal scales — shown as medians, never means\.*

# 5\.  Prediction and calibration

At every week the model fits on as\-of\-week constructs \(attendance, clicks, regularity, score so far, graded ratio\) and predicts final marks on a term it never saw\. Validation error narrows from 16\.24 marks to ~0 across the term; the ±1\.96σ band covers 95–97%; the pass\-probability model climbs from AUC 0\.75 to 0\.997\. Two new figures ask the trust questions: calibration \(a predicted 60 comes in at about 60; mean absolute gap 0\.92 points across deciles\) and fairness \(model error 5\.86 / 5\.86 / 5\.77 marks across IMD groups — equally accurate everywhere, so the equity gap is in outcomes, not in the model\)\.

![](images/image\_24\.png)

*Figure 24\. Validation MAE and the ±1\.96σ band narrow as the term fills; coverage holds near 96%\.*

![](images/image\_25\.png)

*Figure 25\. The reliability diagram: predicted marks in deciles vs observed means, hugging the diagonal\.*

![](images/image\_26\.png)

*Figure 26\. The fairness slice: equal model error in every IMD group\.*

On the live term: 4,806 of 8,000 enrollments sit below p\(pass\) = 0\.5 at week 8\. The caveat travels with the number: MNAR holes keep score\-so\-far conservative, so predicted marks run low and the probability ranking is the usable output; the standing median \(61\.0\) is the fairer level number\.

# 6\.  The dashboard: three personas, their charts

The analysis becomes a working web application: a Flask backend over the cleaned CSVs and a Chart\.js frontend with three personas\. Every chart in the dashboard is shown here on its own — why that chart type, what it shows in the captured views, and the decision it serves\. The college persona is institution\-wide and opens without a sign\-in; the student and instructor sign in by ID\. All thresholds \(60% risk line, 20%/25% absence, 7–9 h sleep, 30 active minutes\) live in one config file, and every chart carries its own honesty note where it needs one\.

## 6\.1  The student's charts

The student's decisions are weekly and personal: should I worry about this course, can I still reach my target, am I sleeping enough\. The captured student is enrolled in BUS205 Marketing with a standing of 59\.7% against a class average of 58\.1% — a realistic in\-between case, exactly where a dashboard has to be useful\.

## Chart 27: Your score per assessment vs the class average

![](images/image\_27\.png)

A line for the student over a dashed class\-average line, ordered by due week — a line because the question is trajectory across the term, not a one\-off ranking\. In the captured course the student's quiz 1 \(53%\) started below the class mean, the midterm \(66%\) beat it, and assignment 2 \(60%\) settled back onto it: the drift happened early and was recovered\. The class average rides along so the score is always read relative to the cohort rather than in isolation\. Serves the student's decision to catch a slide while there is still weight left to recover it\.

## Chart 28: Where you stand in the class

![](images/image\_28\.png)

The class standing distribution as a histogram with the student's position marked by an orange line\. A percentile number alone hides the shape of the class: here the student \(59\.7%\) sits just above the mean \(58\.1%\) in the tallest bin, ahead of about 55% of classmates, with the full spread running from ~25% to ~80%\. The bins also show the trimmed low tail — few recorded standings below 30 — which is the MNAR footprint visible in the student's own view\.

## Chart 29: Weekly absence rate

![](images/image\_29\.png)

Bars of missed sessions per week, orange when a week crosses the red line, on a 50% axis \(relaxed this phase from 0–100% so typical weeks read clearly\)\. This student is the warning case: 35\.7% absent overall and a fully\-missed week 6, which is why the red banner above the charts states the consequence — past 25%, the final exam is at risk\. The chart answers which weeks were missed, not just how much in total\.

## Chart 30: Where your course weight stands

![](images/image\_30\.png)

One stacked bar of the course weight: earned \(17\.9\), lost \(12\.1\) and still\-to\-come \(70\.0\)\. The point is proportion — most of this course has not happened yet, so the standing is provisional and very recoverable\. A donut was considered and rejected: a single part\-to\-whole bar reads faster and lines up with the target planner underneath it\.

## Chart 31: The target planner: pick a final mark, get a per\-item roadmap

![](images/image\_31\.png)

Choosing a target \(60/70/80/90\) computes the average needed on the remaining weight and renders an item\-by\-item roadmap: the score needed per item, the points it banks, and the running total\. In the capture, 70% needs a 75% average on the remaining 70%, and 90% is marked out of reach\. It is a pure frontend calculation from the assessment weights, so it responds instantly and cannot disagree with the recorded grades — the honest version of a what\-if simulator\.

## Chart 32: One assessment clicked: the class distribution with your score marked

![](images/image\_32\.png)

Clicking any assessment opens the class distribution for that item with the student's own score marked in orange, plus a verdict that reads the class median\. The framing adapts: a low median means the item was hard for everyone and a below\-average score is framed against that; a high median frames the same score as a preparation problem\. Same data, different sentence — which is the honest way to talk about a grade\.

## 6\.2  The health charts

## Chart 33: Sleep hours per night

![](images/image\_33\.png)

A daily line with a stepped weekly average and the 7–9 h healthy band in orange\. The stepped average is the readable layer; the thin daily line stays visible so busy nights are not smoothed away\. The captured student averages 6\.5 h with 24 of the last 30 nights under the band — a count, not a judgement\.

## Chart 34: Active minutes per day

![](images/image\_34\.png)

The same construction for movement: daily active minutes against the 30\-minute goal, with the weekly average stepping through\. 16 of the last 30 days were under the goal — the goal line makes the gap readable without a single aggregate hiding it\.

## Chart 35: Days at each stress level

![](images/image\_35\.png)

Stress is ordinal 1–5, so the chart is a frequency count per level with the median in the caption — never a mean, because a mean assumes a spacing the scale never declared\. The counts also show the tail: how many days sat at 4 or 5, which is where pressure actually shows\.

## Chart 36: Days at each mood level

![](images/image\_36\.png)

The same treatment for mood \(1 = low, 5 = high\)\. Showing stress and mood as twin frequency charts makes their inverse relationship visible without computing a single mean — the two scales move against each other, and the picture says so\.

## 6\.3  The instructor's charts

The instructor's decisions are about a class and a moment: who needs an email today, which item was too hard, where next term's crunch weeks are\. The captured course is COM230 Machine Learning: 275 active students, class average 61\.2%, 119 students below that average, 62 at 25%\+ absence, 4 withdrawn\.

## Chart 37: Class grade distribution with the average marked

![](images/image\_37\.png)

The standing histogram of the whole class with the average marked by a vertical line\. It is the first honesty check for the instructor: the average \(61\.2%\) plus the shape \(a long low tail\) say more than either alone, and the caption counts how many students sit below it \(119\)\.

## Chart 38: Mean vs median per assessment

![](images/image\_38\.png)

Bars for the mean, a dashed line for the median, per graded item\. The gap between the two is the skew detector: when the median sits below the mean, low scores are pulling the tail\. The caption suggests re\-teaching when the median falls below 60%\.

## Chart 39: This semester vs past semesters

![](images/image\_39\.png)

The course's average standing per term, with the instructor's own semesters shaded darker than colleagues'\. The question is cohort drift: is this semester different, or is the course itself different? Past averages here sit at 60\.5–61\.5\.

## Chart 40: Workload: weight due per week

![](images/image\_40\.png)

Bars of assessment weight due each week with crunch weeks \(≥30% due\) in orange, plus a cumulative line\. It answers the planning question — where the term's pressure lands — and doubles as a check on the assessment calendar: the reading week carries none\.

## Chart 41: Class attendance by session

![](images/image\_41\.png)

Stacked present/late/absent shares per session, with week/month/all tabs\. In the captured month, attendance holds near 85% with the late share visible as its own layer — the chart separates the "nearly on time" students from the truly absent ones, which a single attendance rate would blur\.

## Chart 42: Platform clicks vs standing

![](images/image\_42\.png)

A scatter of total platform clicks against standing with a fitted line and Spearman's ρ = 0\.35 in the caption — students who use the platform more tend to score higher — and the caption states plainly that this shows association, not cause\. The evaluation notes a refinement: mean daily clicks would be fairer to students with fewer logged days\.

## Chart 43: One assessment clicked: the item's distribution with the mean marked

![](images/image\_43\.png)

The item's class distribution with full summary statistics in the caption \(n, mean, median, SD, range, middle half\), the below\-50 count, and the non\-submitter count\. An instructor reads this before deciding whether an item was unfair or the topic needs re\-teaching\.

## 6\.4  The roster and teaching history

Not every decision needs a chart\. The roster tiles open searchable lists — everyone, below average, absent 25%\+, upcoming items — each row clickable into the per\-student view, each list exportable to CSV\. The needs\-attention page collects the same rows across all of the instructor's current courses with reasons and a priority level; for the captured course that is 275 active students, 119 below the class average, 62 at 25%\+ absence, each row carrying its reasons \("standing 49\.5%, 29% absent, recent drop in scores"\)\.

## Chart 44: Average standing and pass rate per semester

![](images/image\_44\.png)

Two lines over the instructor's terms: average standing and pass rate\. The pass\-rate line only fills in once a semester's final results are out — the current term's points are present but incomplete, and the chart says so rather than hiding them\.

## Chart 45: Final results per semester

![](images/image\_45\.png)

Stacked counts of Distinction, Pass, Fail and Withdrawn per semester\. Stacked counts, not percentages, so a smaller cohort reads as a smaller bar instead of a fake\-looking rate\.

## 6\.5  The college's charts

The college persona is institution\-wide and opens without a sign\-in\. Its decisions are slower and larger: where support goes, whether the college serves every band, how the campus is changing\. Its home screen leads with campus tiles \(1,999 students this term, 40 courses, 89\.0% pass\-any, 2\.0% withdrawn, 84\.8% attendance\) and an attention list computed from thresholds: modules above the 15% fail line \(BIO205 18\.4%, COM101 17\.7%, MTH205 17\.0%, BUS205 16\.2%\), the equity gap against its 5 pp watch line, and the data\-quality note — 48\.1% of submission scores missing, the flagged ART230 anomaly preserved on purpose\.

## Chart 46: The difficulty league: hardest 5 \(red\) vs easiest 5 \(green\)

![](images/image\_46\.png)

Mean recorded score per module, hardest at the bottom\. The league exists for moderation conversations: BIO205 \(56\.5\) versus BUS101 \(64\.7\) is an 8\-point spread, and the chart makes it visible without ranking a whole department\. The missing\-scores caveat sits in the page footnote, because a module's recorded average runs high when its low scores vanish\.

## Chart 47: Fail rate per module, watch line at 15%

![](images/image\_47\.png)

Every module's share of Fail results, orange above the watch line\. The flagged set \(BIO205, COM101, MTH205, BUS205\) is the support\-targeting list; the table beside it carries the counts so nobody reacts to a rate computed on a handful of students\.

## Chart 48: One module's score distribution

![](images/image\_48\.png)

The module's graded scores as a histogram\. The low tail is partly MNAR — missing scores are mostly low ones — so the shape reads optimistic, and the page says so\.

## Chart 49: One module's final results

![](images/image\_49\.png)

The module's outcome mix across all completed terms \(Pass, Distinction, Fail, Withdrawn\), as counts — a module\-level summary the college can compare against the campus mix of 89\.0% pass\-any\.

## Chart 50: Pass\-any rate by IMD band

![](images/image\_50\.png)

Pass\-any per band \(1 = most deprived\)\. The pooled gap between bands 8–10 and 1–3 is 4\.4 pp \(89\.9% vs 85\.4% in the captured view\), and the caption carries the effect size — Cramér's V 0\.052, a real but weak association\. Both halves, always\.

## Chart 51: Withdrawal rate by IMD band

![](images/image\_51\.png)

The other half of the equity story: withdrawal climbs from 1\.2% in band 1 to 4\.7% in band 10\. Deprivation shows up first as leaving, not failing — which changes what support should target\.

## Chart 52: Outcome mix per term

![](images/image\_52\.png)

Stacked Pass / Distinction / Fail / Withdrawn per term\. The stability is the finding: 76\.5/12\.5/9\.0/2\.0 holds across all completed terms, and the live term is partial by design\.

## Chart 53: Attendance per term

![](images/image\_53\.png)

Campus attendance per term: flat at 84\.7–84\.9%\. An honest null — the chart stays in the catalogue so the dashboard cannot accidentally invent a trend\.

## Chart 54: Engagement per term

![](images/image\_54\.png)

Mean clicks per platform record: ~10\.5 in completed terms, slightly lower in the live snapshot \(partial at week 8\)\.

## Chart 55: When students quit

![](images/image\_55\.png)

Withdrawals by term week: an early wave from week 3 \(83\), a lull, then a rise to 104 in week 9 after the midterm\. The shape — not the total — is the message: two windows where retention support could land\.

# 7\.  Limitations

- __MNAR survivor bias\. __48\.1% of scores are missing and mostly the low ones; every score average is ~8\.65 points optimistic\. Outcome rates are unaffected\.
- __Wellbeing opt\-in\. __The diary covers 300 self\-selected students; wellbeing findings describe them only\.
- __A synthetic world\. __Attendance is flat, nobody is late, and streaks do not vary — all by construction\. The catalogue documents the world it has\.
- __Big n, small effects\. __With 32,000 enrollments, p\-values flatter everything; effect sizes \(Cramér's V 0\.052, η²\_H 0\.008\) are the honest sizes and are quoted beside every p\.
- __Live\-term predictions\. __Predicted marks run low because MNAR keeps score\-so\-far conservative; the p\(pass\) ranking and the standing median are the fairer outputs\.
- __Late group is empty\. __The timeliness comparison cannot show a difference because no submission is late; reported as the null it is\.

