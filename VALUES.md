# VALUES — the numbers/analyses this project must produce

Every value = one thing to compute, the formula/source, where it's used. This is
the bridge `SCHEMA.md → EDA → charts → proposal`. Edits should ADD/REMOVE whole
values, keeping the set honest and small. *(Drafted ahead of EDA; frozen with the
proposal.)*

## A. Pipeline & data-quality values (from cleaning_report.json — the "proof" slide)

| # | Value | Source | Chart / use |
|---|---|---|---|
| A1 | Recovery ledger: % of each problem type fixed, exact to planted count | cleaning_report.recovery | one bar per problem type ("provable cleaning") |
| A2 | Device-offset: estimated 0.70 vs planted 0.70 (from data alone) | recovery.device_offset | one-number callout |
| A3 | MNAR bias: observed mean − true mean (percentage points) | recovery.mnar | one-number callout + text |
| A4 | Imputation quality: hit-rates / MAE per field vs chance | recovery.imputation | small matrix |

## B. Data-explanation values (from data/cleaned tables)

| # | Value | Formula | Use |
|---|---|---|---|
| B1 | Outcome mix per term: %Pass / %Distinction / %Fail / %Withdrawn | counts on enrollments (completed terms only) | stacked bar per term; headline KPI |
| B2 | Score distribution | histogram of submissions.score (completed terms) | shape slide, before modeling |
| B3 | Module difficulty | mean weighted score per module | league table + difficulty matrix |
| B4 | Attendance rate overall & per term | 100·observed present/late share in attendance | context KPI |
| B5 | Deadlines pressure: submissions in deadline weeks vs reading week | counts by week | explains modelling dips |

## C. Behaviour → outcome values (the study's core questions)

| # | Value | Formula | Use |
|---|---|---|---|
| C1 | Cormelly: attendance-tertile vs outcome, per vle-tick-tertile | P(pass) for each tercile combo | table + heatmap — the "attendance matters" evidence |
| C2 | Engagement-tercile vs outcome, per prior-gpa tercile | P(pass) | shows effect ABOVE prior ability |
| C3 | Score drop flag rate (last 2 < previous 2 graded −5) + its outcome gap | rate on enrolled; outcome in 6 months | early-warning evidence |
| C4 | 25%-absence flag rate | % enrollments with absence >25% once ≥4 sessions | policy value |
| C5 | Week-by-week early prediction: predicted final mark & band from trained 4 constructs (attendance %, avg weekly clicks, regularity, score-so-far) fit on 2024A/B + 2025A, validated on 2025B; live student faces use 2026A | backtest table: wk MAE / band width / coverage | the prediction-band chart (the "why these values" demo) |

## D. Equity values

| # | Value | Formula | Use |
|---|---|---|---|
| D1 | Pass rate by IMD band (1-10) | group means on completed terms | equity bars |
| D2 | IMD gap in percentage points: band 8-10 vs 1-3 | diff of D1 | one-number KPI |
| D3 | Withdrawal rate by IMD band | same | equity bars |
| D4 | Module difficulty vs withdrawal scatter | B3 + withdrawal % per module | "hard ≠ weed-out" evidence |
| D5 | Gender / program / cohort breakdown of outcomes | group tables | completeness check |

## E. Wellbeing values (cohort only)

| # | Value | Formula | Use |
|---|---|---|---|
| E1 | Sleep centroid by week of term; dip before weeks w/ deadlines | weekly mean sleep + marker | the wellbeing timeline chart |
| E2 | Sleep vs weighted score correlation, before vs AFTER device-offset fix | corr on completed-term cohort | shows the systematic-error repair mattering |
| E3 | Stress/mood medians by week (ordinal → median) | weekly medians | ordinal-correct visualization |

## F. Personas → which values each dashboard rows show

- **Student**: B2 (their own score), C5, C3/C4 flags, E1 if cohort, B deadlines
- **Instructor**: C1/C2 for their offering, C3 roster w/ reasons, B3, A-values for self-audit
- **College**: B1 trends, D1-D2 equity, D4 scatter, A ledger (transparency)
