# =====================================================================
# SECTION 5 - students: the registry office.
# For each student we draw ONE shared "diligence" factor, then the three
# visible constructs are diligence-scaled plus their own noise. Read the
# formulas aloud:  ability = 2.8 + 3.2*(diligence-0.6) - 0.24*((imd-1)/9)
#                       + N(0,0.40)
#                    engagement = 0.55 + 0.8*(diligence-0.6) - 0.10*((imd-1)/9)
#                       + N(0,0.10)
#                    commitment = 0.6 + 0.8*(diligence-0.6) - 0.12*((imd-1)/9)
#                       + N(0,0.10)
# so the three correlate (shared diligence) but not deterministically; the
# constants are chosen so each marginal lands on its stated law:
# ability ~ N(2.8, 0.6), engagement ~ N(0.55, 0.18), commitment ~ N(0.6, 0.2).
# The IMD drag is CALIBRATED SMALL (few-pp outcome gradient, like reality) and
# is documented at the draw site below.
# =====================================================================

from gen.config import ABILITY_HI, ABILITY_LO, ABILITY_MU, DEPTS, DEPT_WEIGHTS, \
    PROGRAMS, REGIONS
from gen.names import pick_unique_name
from gen.rng import clip, rf, rgauss, rint, roll_weighted, rpick


def build_students(n_students, modules):
    students = []
    seen, counts = set(), {}
    for i in range(n_students):
        gender, first, last = pick_unique_name(seen, counts)
        diligence = clip(rgauss(0.6, 0.2), 0.05, 1.0)          # hidden driver
        # IMD decile 1-10, mid-low weighted; region + residency + commute:
        # drawn FIRST because the deprivation band feeds the drag below.
        imd = int(roll_weighted(list(range(1, 11)),
                                [4, 5, 6, 7, 8, 7, 6, 5, 4, 3]))
        region, reg_commute, _ = rpick(REGIONS)
        resident = rf() < 0.38
        commute = 0 if resident else reg_commute + rint(0, 45)
        # SOCIO-ECONOMIC DRAG (audited addition: the first full run showed
        # D2 = 0.0 — the equity question was unanswerable because no law
        # connected deprivation to outcomes). Calibrated SMALL on purpose:
        # real IMD outcome gaps are a few percentage points, so band 10
        # carries at most ~0.24 GPA-points of drag (~4 marks), ~0.10 on
        # engagement and ~0.12 on commitment. Big synthetic gaps would be
        # a distortion, not realism.
        penalty = (imd - 1) / 9.0
        # Realism pass: the diligence multiplier (2.35 -> 3.2) and the residual
        # (0.40 -> 0.75) widen the ability spread from sd ~0.6 to ~1.0 while
        # keeping the shared-diligence correlation structure. At the old
        # spread the weighted-mark sd was ~11.8 against a 40 pass line, so
        # only 0.4% of enrollments failed; the wider spread lands ~3-4%.
        ability = clip(ABILITY_MU + 3.2 * (diligence - 0.6) - 0.24 * penalty
                       + rgauss(0, 0.75), ABILITY_LO, ABILITY_HI)
        engagement = clip(0.55 + 0.8 * (diligence - 0.6) - 0.10 * penalty
                          + rgauss(0, 0.10), 0.05, 1.0)
        commitment = clip(0.6 + 0.8 * (diligence - 0.6) - 0.12 * penalty
                          + rgauss(0, 0.10), 0.05, 1.0)
        # program choice
        dept = roll_weighted(DEPTS, DEPT_WEIGHTS)
        cohort_year = int(roll_weighted([2023, 2024, 2025], [0.35, 0.40, 0.25]))
        students.append({
            "student_id": "S%04d" % (i + 1), "first_name": first,
            "last_name": last, "gender": gender, "cohort_year": cohort_year,
            "program": PROGRAMS[dept], "dept": dept, "imd_band": imd,
            "region": region, "campus_resident": resident,
            "commute_minutes": commute,
            "prior_gpa": round(ability, 2),      # registry sees a rounded GPA
            "diligence": round(diligence, 4), "ability": round(ability, 4),
            "engagement": round(engagement, 4), "commitment": round(commitment, 4),
        })
    return students
