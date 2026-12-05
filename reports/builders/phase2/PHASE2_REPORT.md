<div class="cover">

<p class="cover-kicker">AMS 1910 · Introduction to Data Science · Phase 2</p>

# Dataset Description, Organization, and Validation

<p class="cover-team">Omar Afifi (202500344)<br/>Mohamed Sherif (202500409)<br/>Doaa Mostafa (202302673)</p>

<p class="cover-meta">Instructor: Yahia Tohamy · November 2026</p>

</div>

## 1. Introduction

This report describes our dataset: how it was generated, how the tables fit together, what every column means, how we checked quality, and how the dashboard computes grades.

We made all of the data ourselves with our own Python scripts. We wrote a small program that builds the data from simple rules. One seed string — `"MyCampus"` — controls every random draw, so anyone who runs the same three commands gets the exact same tables back. This also gives us a big advantage: the program knows the true values, so we can put problems into the data and then prove that our cleaning fixed them.

The dataset shows one small campus across five terms (2024A to 2026A). The last term is frozen at week 8, like a "today" snapshot. The headline numbers: 2,000 students, 40 courses, 200 course offerings, 40,000 enrollments, 1,800 graded items, about 333,000 grades, 3.1 million daily activity logs, 0.8 million attendance records, and 117,600 wellbeing diary rows from 300 opt-in students.

We also put realistic problems into the data on purpose — missing values, duplicates, wrong units, a biased sensor. Section 4 lists every problem and how we fixed it, with proof. The raw and cleaned versions are both shipped, so nothing is hidden.

## 2. Dataset Architecture

Think of the campus as six offices. Each office keeps its own tables — twelve in total:

1. **Registry** → `students`, `instructors` — shows who exists
2. **Catalogue & timetable** → `modules`, `terms`, `course_offerings` — shows what is running, when, and taught by whom
3. **Registration** → `enrollments` — shows who takes what; the final grades live here
4. **Lecture hall** → `lectures`, `attendance` — shows what was scheduled, and who showed up
5. **Exams office** → `assessments`, `submissions` — shows what was graded, and who scored what
6. **Apps** → `activity` (the learning platform) and `wellbeing` (the opt-in sleep diary)

Every child table carries a foreign key back to its parent, so the twelve tables form one model. The three links the manual highlights all work through it: Courses → Assessments (one course has many graded items), Students → Grades (one student has many submissions), Assessments → Grades (one assessment has many submissions).

## 3. Data Dictionary

For every column we list: **data type** (Text, Whole Number, Decimal or Date), key type, and **measurement level**. The levels matter in practice: we take **medians** for ordinal scales (stress, mood, IMD band) because the gaps between levels are not real quantities. We take **means** freely for ratio scales, where zero means "none". We never average an ordinal scale.

### Table 1: students

| Column          | Data Type    | Key | Level                        | Description                             | Example              |
| --------------- | ------------ | --- | ---------------------------- | --------------------------------------- | -------------------- |
| student_id      | Text         | PK  | Nominal (unique label)       | Unique student key                      | S0043                |
| first_name      | Text         | —   | Nominal                      | First name                              | Priya                |
| last_name       | Text         | —   | Nominal                      | Family name                             | O'Connor             |
| gender          | Text         | —   | Nominal (2 categories)       | Female / Male                           | Female               |
| cohort_year     | Whole Number | —   | Interval (calendar position) | Year the student joined                 | 2024                 |
| program         | Text         | —   | Nominal                      | Degree program                          | BSc Computer Science |
| imd_band        | Whole Number | —   | Ordinal (10 ordered bands)   | Home deprivation decile 1–10            | 7                    |
| region          | Text         | —   | Nominal                      | Home region                             | South East           |
| campus_resident | Text         | —   | Nominal (boolean)            | Lives on campus (true/false)            | false                |
| commute_minutes | Whole Number | —   | Ratio (true zero)            | Typical commute; 0 = lives in residence | 35                   |
| prior_gpa       | Decimal      | —   | Ratio (0–4 scale)            | GPA before these terms                  | 2.9                  |

### Table 2: instructors

| Column        | Data Type    | Key | Level                  | Description        | Example |
| ------------- | ------------ | --- | ---------------------- | ------------------ | ------- |
| instructor_id | Whole Number | PK  | Nominal (unique label) | Unique teacher key | 12      |
| first_name    | Text         | —   | Nominal                | First name         | Diya    |
| last_name     | Text         | —   | Nominal                | Family name        | Jones   |
| department    | Text         | —   | Nominal                | Owning department  | Math    |

### Table 3: modules

| Column        | Data Type    | Key | Level                  | Description       | Example     |
| ------------- | ------------ | --- | ---------------------- | ----------------- | ----------- |
| module_code   | Text         | PK  | Nominal (unique label) | Course code       | MTH210      |
| title         | Text         | —   | Nominal                | Course title      | Probability |
| credit_points | Whole Number | —   | Ratio (true zero)      | Credit weight     | 15          |
| department    | Text         | —   | Nominal                | Owning department | Math        |

### Table 4: terms

| Column     | Data Type | Key | Level                        | Description                | Example     |
| ---------- | --------- | --- | ---------------------------- | -------------------------- | ----------- |
| term_id    | Text      | PK  | Nominal (unique label)       | Term key (year + half)     | 2025A       |
| term_name  | Text      | —   | Nominal                      | Human-readable name        | Autumn 2025 |
| start_date | Date      | —   | Interval (calendar position) | First Monday               | 2025-09-29  |
| end_date   | Date      | —   | Interval (calendar position) | Last day of week 12        | 2025-12-19  |
| is_current | Text      | —   | Nominal (boolean)            | Marks the frozen live term | false       |

### Table 5: course_offerings

| Column        | Data Type    | Key              | Level                  | Description                | Example |
| ------------- | ------------ | ---------------- | ---------------------- | -------------------------- | ------- |
| offering_id   | Whole Number | PK               | Nominal (unique label) | One module run in one term | 60      |
| module_code   | Text         | FK → modules     | Nominal                | Which course               | MTH210  |
| term_id       | Text         | FK → terms       | Nominal                | Which term                 | 2026A   |
| instructor_id | Whole Number | FK → instructors | Nominal                | Who teaches it             | 12      |

### Table 6: enrollments

| Column          | Data Type    | Key                   | Level                        | Description                                                    | Example     |
| --------------- | ------------ | --------------------- | ---------------------------- | -------------------------------------------------------------- | ----------- |
| enrollment_id   | Whole Number | PK                    | Nominal (unique label)       | One student taking one offering                                | 51201       |
| student_id      | Whole Number | FK → students         | Nominal                      | The student                                                    | S0043       |
| offering_id     | Whole Number | FK → course_offerings | Nominal                      | The course run                                                 | 60          |
| registered_on   | Date         | —                     | Interval (calendar position) | Registration date                                              | 2025-09-27  |
| unregistered_on | Date         | —                     | Interval (calendar position) | Drop date; blank = stayed to the end                           | 2025-10-30  |
| final_result    | Text         | —                     | Nominal (4 outcomes)         | Pass / Distinction / Fail / Withdrawn; blank while a term runs | Distinction |

### Table 7: lectures

| Column       | Data Type    | Key                   | Level                        | Description           | Example    |
| ------------ | ------------ | --------------------- | ---------------------------- | --------------------- | ---------- |
| lecture_id   | Whole Number | PK                    | Nominal (unique label)       | One scheduled session | 901        |
| offering_id  | Whole Number | FK → course_offerings | Nominal                      | The course run        | 60         |
| week         | Whole Number | —                     | Interval (term position)     | Term week number      | 5          |
| date         | Date         | —                     | Interval (calendar position) | The actual day        | 2025-11-03 |
| session_type | Text         | —                     | Nominal (2 categories)       | Lecture or lab        | lecture    |

### Table 8: attendance

| Column        | Data Type    | Key           | Level                  | Description             | Example |
| ------------- | ------------ | ------------- | ---------------------- | ----------------------- | ------- |
| attendance_id | Whole Number | PK            | Nominal (unique label) | Surrogate key           | 77043   |
| lecture_id    | Whole Number | FK → lectures | Nominal                | The session             | 901     |
| student_id    | Whole Number | FK → students | Nominal                | Who was expected        | S0043   |
| status        | Text         | —             | Nominal (3 categories) | Present / late / absent | late    |

### Table 9: assessments

| Column          | Data Type    | Key                   | Level                    | Description                               | Example |
| --------------- | ------------ | --------------------- | ------------------------ | ----------------------------------------- | ------- |
| assessment_id   | Whole Number | PK                    | Nominal (unique label)   | One graded item per offering              | 6905    |
| offering_id     | Whole Number | FK → course_offerings | Nominal                  | The course run                            | 60      |
| assessment_type | Text         | —                     | Nominal (4 categories)   | Quiz / assignment / midterm / final exam  | quiz    |
| item_no         | Whole Number | —                     | Ordinal (sequence)       | Which of its kind (1st quiz, 2nd quiz…)   | 2       |
| weight_pct      | Whole Number | —                     | Ratio (true zero)        | Syllabus weight; sums to 100 per offering | 10      |
| week_due        | Whole Number | —                     | Interval (term position) | Due week in the term calendar             | 5       |
| max_score       | Whole Number | —                     | Ratio (true zero)        | Maximum points                            | 100     |

### Table 10: submissions

| Column        | Data Type    | Key              | Level                        | Description                               | Example    |
| ------------- | ------------ | ---------------- | ---------------------------- | ----------------------------------------- | ---------- |
| submission_id | Whole Number | PK               | Nominal (unique label)       | Surrogate key                             | 33012      |
| assessment_id | Whole Number | FK → assessments | Nominal                      | The graded item                           | 6905       |
| student_id    | Whole Number | FK → students    | Nominal                      | Who handed it in                          | S0043      |
| submitted_on  | Date         | —                | Interval (calendar position) | Hand-in date                              | 2025-11-14 |
| score         | Decimal      | —                | Ratio (true zero)            | 0–100; blank = not graded, never a fake 0 | 71         |

### Table 11: activity

| Column      | Data Type    | Key                   | Level                        | Description              | Example    |
| ----------- | ------------ | --------------------- | ---------------------------- | ------------------------ | ---------- |
| activity_id | Whole Number | PK                    | Nominal (unique label)       | Surrogate key            | 90041      |
| offering_id | Whole Number | FK → course_offerings | Nominal                      | The course run           | 60         |
| student_id  | Whole Number | FK → students         | Nominal                      | The student              | S0043      |
| date        | Date         | —                     | Interval (calendar position) | The day                  | 2025-11-10 |
| clicks      | Whole Number | —                     | Ratio (true zero)            | Platform events that day | 37         |

### Table 12: wellbeing

| Column         | Data Type    | Key               | Level                        | Description               | Example    |
| -------------- | ------------ | ----------------- | ---------------------------- | ------------------------- | ---------- |
| student_id     | Whole Number | PK (with date)    | Nominal                      | Opt-in student            | S0120      |
| date           | Date         | PK (with student) | Interval (calendar position) | Diary day — composite key | 2025-11-10 |
| sleep_hours    | Decimal      | —                 | Ratio (true zero)            | Sleep in hours            | 6.4        |
| stress_level   | Whole Number | —                 | Ordinal (1–5 Likert)         | Self-reported stress      | 4          |
| mood           | Whole Number | —                 | Ordinal (1–5 Likert)         | Self-reported mood        | 3          |
| active_minutes | Whole Number | —                 | Ratio (true zero)            | Movement minutes          | 43         |
| device         | Text         | —                 | Nominal (2 categories)       | Diary app device brand    | A          |

## 4. Data Quality Checks

### 4.1 The problems we planted — and how we cleaned them

Every problem below comes from the course manual's taxonomy. The raw data fails the manual's five checks on purpose; the cleaned data passes all of them.

| Problem                               | What it is                                                                         | How we cleaned it                                                                                                            |
| ------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Label chaos — consistency | Gender and region written in three spellings each (~120 cells) | The cleaning stage groups every spelling variant into one family by folding case and removing hyphens, then picks the most frequent spelling in each family as the official one. We use identity, not fuzzy matching, because a similarity rule once merged North West with South West — different places. All 120 planted cells came back to their original spelling. |
| Impossible values — validity | GPA above 4.0 (13 students); stress 0 or 6 on a 1–5 scale | The cleaning stage checks every column against its declared domain: GPA must sit between 0 and 4, stress and mood between 1 and 5. A value outside the domain cannot be repaired, only rejected, so it becomes NULL. After cleaning, no out-of-domain value survives. |
| Garbage tokens — validity | "n/a", "-", "" in about 9,300 cells | Before any parsing, the cleaning stage replaces every placeholder token with a real NULL, so the numeric columns convert cleanly. Tokens and honest blanks (results not out yet) are counted separately, so the cleaning numbers cannot be inflated by blanks that were never garbage. |
| EU dates — consistency | About 6,700 dates written DD/MM/YYYY | The cleaning stage looks for a day value above 12 in a date column — no such date exists in month position, so the format is proven for the whole column and every value in it is converted to ISO. All 6,672 submission dates and 61 lecture dates came back exactly right. |
| Duplicates — uniqueness | 12,400 exact duplicate activity rows; 1,000 conflicting submissions | Exact copies are removed with a stated tie-break: keep the row with the lowest ID. Conflicting submissions (same student, same item, different scores) get a second rule: scores within 5 points are merged to their mean, otherwise the more complete row wins. After cleaning, no duplicate keys remain anywhere. |
| Device bias — systematic error | Every device-A diary row reads sleep +0.7 h | The cleaning stage compares device-A and device-B sleep on the same calendar days. The difference between the groups is the offset, because the devices should agree on an average day. We estimated 0.7022 h and subtracted it from every device-A row — the true planted value was 0.70 h, so our estimate missed it by only 0.002. |
| Unit chaos — validity | About 940 sleep values written in minutes | The cleaning stage flags every sleep value above 24 — impossible in hours — and divides those by 60. 98.7% came back exactly right; the few misses had companion problems and are logged in the report. |
| MCAR blanks — missing data | Random diary blanks, about 1.5% of cells | Pure-chance blanks can be filled from the same student's surrounding days: the cleaning stage uses the median of the ±5-day window, falling back to the student's overall median. Hit rates are measured against the true values, because we know them. |
| MAR band — missing data | IMD band missing for about 28% of commuting students (tied to a column we can see) | The missingness depends on commuting status, which the data records — so the cleaning stage fills each gap with the most common band among students in the same region. This keeps the equity analysis possible, and its hit rate is reported honestly. |
| MNAR scores — missing data | Low scores go missing much more often (about 16% of scores overall, 96% of true sub-40 scores) | We deliberately do not fill these in. Any number we insert would be a guess, and because the missing scores were mostly low ones, the guess would make the whole course look better than it really is. So the cleaned table keeps them blank, and we report the damage instead: the surviving scores average about 3.2 points above the true mean. |
| Point outliers — outliers | A few 999 scores (impossible) and real 0s | The cleaning stage draws a line we can defend: a 999 breaks the 0–100 domain, so it becomes NULL; a 0 is inside the domain and a real student can earn one, so zeros are kept and treated as tail values, not defects. 23 nines were nulled, 28 zeros kept. |
| Bot bursts — collective outliers | 2–3-day walls of 20,000–40,000 clicks per day, on 6 students | A single huge day can be a real student on deadline night, so the rule needs both a relative and an absolute test: at least 20× the student's own recent median AND at least 2,000 clicks, confirmed over several days in the same week. Rows passing both are bots and removed — all 17, with no false alarms. |
| Contextual spike — outliers | One course's whole reading week inflated about 8× | Every day in that week is plausible on its own; the anomaly is the week's pattern against the rest of the campus. The cleaning stage flags the offering in the report but never deletes the rows — removing a whole course's evidence silently is worse than a visible flag. |
| Weight break — validity | 4 offerings whose weights sum to 92% | The cleaning stage rescales each broken offering's weights proportionally so they sum to exactly 100, using largest-remainder rounding. All 200 offerings pass after repair. One honest note: the sums are exact, but the individual item weights match the originals only about 11% of the time — we say so rather than pretend. |
| Backdated submissions — date sequence | 40 submissions dated before their item existed | A hand-in before the item was assigned is impossible, and the true date cannot be recovered — so the cleaning stage drops the row entirely. 40 planted, 40 dropped, none survive. |

Three of these deserve a second look. The **device bias** is systematic error: one constant offset for a whole group of devices, and more data only makes it worse — so we estimate it from the data instead of guessing, and our estimate missed the truth by only 0.002. The **MNAR scores** are our most important "do nothing": filling them would make every result look better than it is, so we leave them blank and report the bias instead. And the **weight repair** has an honest limit: the totals are exactly right, but the individual item weights match the originals only about 11% of the time — we say so instead of pretending.

### 4.2 The five checks — final results

We ran the manual's five checks on both versions with one script (`quality_checks.py`), so this table is generated evidence, not hand-typed.

| Quality rule               | How we checked it                             | Raw result                   | Cleaned result           |
| -------------------------- | --------------------------------------------- | ---------------------------- | ------------------------ |
| 1. Unique IDs              | Key counts + group-by checks on all 12 tables | Fail — 18,137 duplicate rows | Pass — 0                 |
| 2. Weights = 100           | Sum of weights per offering                   | Fail — 4 offerings at 92%    | Pass — 200 of 200 at 100 |
| 3. Scores within limits    | Range filters on scores, stress, mood, GPA    | Fail — 615 violations        | Pass — 0                 |
| 4. Valid date sequences    | Every submission compared to its due date     | Fail — 40 backdated          | Pass — 0                 |
| 5. Ungraded = blank, not 0 | Future items scanned for early scores         | Pass                         | Pass                     |

## 5. Relationship Diagram

The diagram below shows all twelve tables and how they connect. Almost every link is **1-to-N**: one student has many enrollments, one offering has many lectures, one assessment has many submissions. Two links are true **many-to-many** connections, built with a middle table: students ↔ lectures (through `attendance`, one row per student per session) and students ↔ courses (through `enrollments`). There are no 1-to-1 links: no two of our tables hold the same thing, so we never need one. The same diagram ships as `diagram.pdf` — a single page sized exactly to the diagram, so every label stays readable.

```mermaid
erDiagram
    STUDENTS ||--o{ ENROLLMENTS : "enrolls in (1 to N)"
    OFFERINGS ||--o{ ENROLLMENTS : "is taken by (1 to N)"
    MODULES ||--o{ OFFERINGS : "runs as (1 to N)"
    TERMS ||--o{ OFFERINGS : "schedules (1 to N)"
    INSTRUCTORS ||--o{ OFFERINGS : "teaches (1 to N)"
    OFFERINGS ||--o{ LECTURES : "holds (1 to N)"
    LECTURES ||--o{ ATTENDANCE : "records (1 to N)"
    STUDENTS ||--o{ ATTENDANCE : "attends (1 to N)"
    OFFERINGS ||--o{ ASSESSMENTS : "assigns (1 to N)"
    ASSESSMENTS ||--o{ SUBMISSIONS : "receives (1 to N)"
    STUDENTS ||--o{ SUBMISSIONS : "hands in (1 to N)"
    STUDENTS ||--o{ ACTIVITY : "generates (1 to N)"
    OFFERINGS ||--o{ ACTIVITY : "collects (1 to N)"
    STUDENTS ||--o{ WELLBEING : "logs diary (1 to N)"
```

## 6. Grade Calculation Logic

This section is the dashboard's grade formula, written out.

- **Percentage score** = score / max_score × 100
- **Weighted contribution** = percentage score × the item's syllabus weight
- **Current standing** = total weighted earned / total weight graded × 100

We divide only by the weights graded so far. That keeps the number honest at week 8: work that has not happened yet never drags the average down.

**Worked example.** A student in a course with our standard blueprint (quizzes 10% each, assignments 10% each, midterm 10%, final exam 20%) has had four items graded:

| Assessment   | Weight | Student score | Weighted earned |
| ------------ | ------ | ------------- | --------------- |
| Quiz 1       | 10%    | 80/100        | 8.0             |
| Quiz 2       | 10%    | 90/100        | 9.0             |
| Assignment 1 | 10%    | 70/100        | 7.0             |
| Midterm      | 10%    | 85/100        | 8.5             |

- Total weighted earned = 8.0 + 9.0 + 7.0 + 8.5 = **32.5**
- Total weight graded = 10 + 10 + 10 + 10 = **40%**
- **Current standing = 32.5 / 40 × 100 = 81.25%**, based on 40% of the course weight.

1. **Ungraded work stays blank.** A future assignment is never entered as 0 — that would drag the average down before the work exists. Pending items carry a blank score in the grades export.
2. **Weights always sum to 100.** The generator guarantees it, quality check #2 verifies it, and the cleaning stage repairs any offering that drifts.

_The submission ZIP contains this report, `diagram.pdf`, and `data/` — the full twelve-table dataset in raw and cleaned form, plus a README that explains the layout and how to reproduce it from the `"MyCampus"` seed._
