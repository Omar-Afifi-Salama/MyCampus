# =====================================================================
# SECTION 4 - the reference tables: terms, modules, instructors.
# Each table is one "office form": calendar office, catalogue office, HR.
# =====================================================================

from datetime import date, timedelta

from gen.config import DEPTS, MODULE_NUMS, MODULE_TITLES, TERM_CALENDAR, TERM_LEN_DAYS
from gen.names import pick_unique_name
from gen.rng import rf, roll_weighted


def parse_date(s):
    """ISO string -> datetime.date."""
    y, m, d = (int(p) for p in s.split("-"))
    return date(y, m, d)


def build_terms(n_terms):
    """Calendar office: one row per term, end = start + 12 weeks - 1 day.
    The last term in the run is flagged is_current (the 'as-of' term)."""
    terms = []
    for i, (tid, start_s) in enumerate(TERM_CALENDAR[:n_terms]):
        start = parse_date(start_s)
        end = start + timedelta(days=TERM_LEN_DAYS - 1)
        label = "Autumn" if tid.endswith("A") else "Spring"
        terms.append({"term_id": tid, "term_name": "%d %s" % (start.year, label),
                      "start": start, "end": end, "is_current": i == n_terms - 1,
                      "index": i})
    return terms


def build_modules(n_modules):
    """Catalogue office: module_code = dept prefix + number (COM101...).
    Each module gets ONE permanent popularity weight (drawn once from the
    stream) that gently biases which modules students pick, in every term,
    plus ONE permanent difficulty_offset ~ U(-6, +6) marks: per-module
    difficulty ±6 marks — so the module league table and difficulty-vs-dropout
    scatter have real spread (the offset follows the module everywhere it
    runs; the per-(offering, item) jitter U(-3,3) in gen/grades.py stacks on
    top of it)."""
    modules = []
    per_dept = -(-n_modules // len(DEPTS))          # ceil split over depts
    for d_i, dept in enumerate(DEPTS):
        for j in range(per_dept):
            if len(modules) >= n_modules:
                break
            code = dept + str(MODULE_NUMS[j])
            title = MODULE_TITLES[dept][j]
            # credit points: one draw among 10/15/20, mid-weighted
            cp = roll_weighted((10, 15, 20), (0.20, 0.55, 0.25))
            modules.append({"module_code": code, "title": title,
                            "credit_points": cp, "department": dept,
                            "index": len(modules),
                            "popularity": 0.6 + rf() * 0.9,
                            # per-module difficulty ±6 marks (see docstring)
                            "difficulty_offset": rf() * 12 - 6})
    assert len(modules) == n_modules
    return modules


def build_instructors(n_instructors):
    """HR office: n instructors, dealt round-robin onto the 8 departments,
    so each department has its own pool of teaching staff."""
    instructors = []
    seen, counts = set(), {}
    for i in range(n_instructors):
        gender, first, last = pick_unique_name(seen, counts)
        instructors.append({"instructor_id": "I%02d" % (i + 1),
                            "first_name": first, "last_name": last,
                            "department": DEPTS[i % len(DEPTS)]})
    return instructors
