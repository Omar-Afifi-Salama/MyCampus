# =====================================================================
# SECTION 1 - CONFIG: all "knobs" of the synthetic world live here.
# A student defending this file reads this section top-to-bottom and can
# explain every constant in one sentence.
# =====================================================================

SEED = "MyCampus"              # the single seed for the single RNG stream.
                               # A STRING seed: python's random.Random hashes
                               # str/bytes seeds with SHA-512 (version=2), so
                               # "MyCampus" is as deterministic as an int -- and
                               # reads as a reproducibility story, not a number.

# Term calendar (frozen in SCHEMA.md). Each term = 12 teaching weeks starting
# on a Monday. The LAST term in a run is "current" and is frozen at week 8.
TERM_CALENDAR = [
    ("2024A", "2024-09-30"),   # Autumn 2024
    ("2024B", "2025-02-03"),   # Spring 2025
    ("2025A", "2025-09-29"),   # Autumn 2025
    ("2025B", "2026-02-02"),   # Spring 2026
    ("2026A", "2026-09-28"),   # Autumn 2026 (the "current" term in full scale)
]
WEEKS = 12                     # teaching weeks per term
TERM_LEN_DAYS = WEEKS * 7      # the full 84-day term window (start..end)
READING_WEEK = 7               # week with NO lectures (honest calendar gap)
CURRENT_WEEK = 8               # "today" = end of week 8 of the current term
FREEZE_OFFSET = CURRENT_WEEK * 7 - 1   # day offset of end of week 8 (55 days)

# Grade blueprint (frozen in SCHEMA.md, sums to 100):
# quiz x3 @10 (weeks 2,5,8), assignment x4 @10 (weeks 3,6,9,11),
# midterm @10 (week 6), final exam @20 (week 12). Nine graded items.
GRADE_BLUEPRINT = [
    ("quiz",        1, 10,  2),
    ("assignment",  1, 10,  3),
    ("quiz",        2, 10,  5),
    ("assignment",  2, 10,  6),
    ("midterm",     1, 10,  6),
    ("quiz",        3, 10,  8),
    ("assignment",  3, 10,  9),
    ("assignment",  4, 10, 11),
    ("final_exam",  1, 20, 12),
]
assert sum(b[2] for b in GRADE_BLUEPRINT) == 100, "blueprint must sum to 100"

# Deadline-pressure dips (real patterns, not MRN "quirks"): items DUE in week 6
# (assignment + midterm same week, the deadline-heavy week) score about 5 pts
# lower; items due in week 8 (first week after the reading week) score about
# 4 pts lower. Week 7 has no due items, so submissions never land in week 7.
WEEK6_DIP = 5
GRADE_CURVE = 17          # flat curve: lifts every score, campus mean lands near 75
POST_READING_DIP = 4
# Truncation: the current term is frozen at the end of week 8 (today).

# The two generation scales (tests/demo vs the full SCHEMA.md world).
SCALES = {
    "small": {"students": 60,   "modules": 6,  "terms": 2, "wellbeing": 12,  "instructors": 80},
    "full":  {"students": 2000, "modules": 40, "terms": 5, "wellbeing": 300, "instructors": 80},
}

# FROZEN exact headers (byte contract from SCHEMA.md; asserted at write time).
FROZEN_HEADERS = {
    "students": "student_id,first_name,last_name,gender,cohort_year,program,imd_band,region,campus_resident,commute_minutes,prior_gpa",
    "instructors": "instructor_id,first_name,last_name,department",
    "modules": "module_code,title,credit_points,department",
    "terms": "term_id,term_name,start_date,end_date,is_current",
    "course_offerings": "offering_id,module_code,term_id,instructor_id",
    "enrollments": "enrollment_id,student_id,offering_id,registered_on,unregistered_on,final_result",
    "lectures": "lecture_id,offering_id,week,date,session_type",
    "attendance": "attendance_id,lecture_id,student_id,status",
    "assessments": "assessment_id,offering_id,assessment_type,item_no,weight_pct,week_due,max_score",
    "submissions": "submission_id,assessment_id,student_id,submitted_on,score",
    "activity": "activity_id,offering_id,student_id,date,clicks",
    "wellbeing": "student_id,date,sleep_hours,stress_level,mood,active_minutes,device",
}

# Departments, the degree program we invent per department, and how popular
# each program is with applicants (weights sum to 1).
DEPTS = ["COM", "MTH", "BUS", "PSY", "ENG", "BIO", "CHI", "ART"]
PROGRAMS = {
    "COM": "BSc Computer Science",  "MTH": "BSc Mathematics",
    "BUS": "BBA Business Admin",    "PSY": "BSc Psychology",
    "ENG": "BA English",            "BIO": "BSc Biology",
    "CHI": "BA Chinese Studies",    "ART": "BA Fine Art",
}
DEPT_WEIGHTS = [0.26, 0.12, 0.15, 0.15, 0.08, 0.12, 0.05, 0.07]
assert abs(sum(DEPT_WEIGHTS) - 1.0) < 1e-9

# Module titles per department (first N are used, one title per module).
MODULE_TITLES = {
    "COM": ["Intro to Programming", "Data Structures", "Databases", "Machine Learning", "Operating Systems"],
    "MTH": ["Calculus I", "Linear Algebra", "Probability", "Statistics", "Optimisation"],
    "BUS": ["Principles of Management", "Accounting", "Marketing", "Business Analytics", "Strategy"],
    "PSY": ["Intro to Psychology", "Cognitive Psychology", "Social Psychology", "Research Methods", "Neuroscience"],
    "ENG": ["Academic Writing", "Literature Survey", "Linguistics", "Creative Writing", "Digital Media"],
    "BIO": ["Cell Biology", "Genetics", "Ecology", "Microbiology", "Physiology"],
    "CHI": ["Chinese I", "Chinese II", "Chinese Culture", "Business Chinese", "Chinese Literature"],
    "ART": ["Art History", "Design Studio", "Digital Art", "Photography", "Art Theory"],
}
# Module level numbers: dept letter + number, e.g. COM101, COM120, COM205...
MODULE_NUMS = [101, 120, 205, 230, 310]

# Regions (canonical spellings; the messy script owns the l8r label chaos) and
# a base commute time per region, plus how likely a flat share of students is.
REGIONS = [("North", 22, 0.16), ("North West", 26, 0.13), ("Yorkshire", 24, 0.12),
           ("Midlands", 18, 0.13), ("London", 32, 0.14), ("South East", 30, 0.12),
           ("South West", 25, 0.10), ("Scotland", 28, 0.10)]

# Hidden "constructs" (stated in SCHEMA.md behaviour laws):
#   ability (GPA 0-4) drives scores; engagement (0-1) drives clicks;
#   commitment (0-1) drives attendance. All three correlate through ONE shared
#   hidden "diligence" draw, but each keeps its own residual noise, so the
#   correlations are real but not deterministic.
# NOTE: ABILITY_MU/ABILITY_SD are the documented INTENT (ability ~ N(2.8, 1.0)
# after the realism pass); the actual draw composes diligence + residual in
# gen/students.py, calibrated to land that spread. The original 0.6 spread put
# the whole campus within ~3 SD of the pass line, so only 0.4% ever failed.
ABILITY_MU, ABILITY_SD, ABILITY_LO, ABILITY_HI = 2.8, 1.0, 0.5, 4.0

# Limits (grade thresholds) come straight from SCHEMA.md.
GRADE_PASS, GRADE_DISTINCTION = 40, 70

# Weekly click rhythm by day-of-week (Mon..Sun): weekends are near-zero
# ("zero-ish"), and the reading week (week 7) is a second low trough because
# campus is on break - both are STATED BEHAVIOUR LAWS in SCHEMA.md.
RHYTHM = (1.00, 0.92, 0.96, 0.92, 0.72, 0.16, 0.20)
CLICK_BASE = 30.0            # clicks/day for engagement=1, affinity=1
READING_FACTOR = 0.35        # extra trough for week 7 (behaviour law, not a bug)

# Wellbeing laws: sleep ~ N(7, 0.9), a -0.8h dip over the 7 days BEFORE each
SLEEP_MU, SLEEP_SD, SLEEP_DIP = 7.0, 0.9, 0.8

# Outcome grade bounds and computed-side limits a a a.
GRADE_NULL = ""   # empty cell = NULL in current term (result not yet official)
