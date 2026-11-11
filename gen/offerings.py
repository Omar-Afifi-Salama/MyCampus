# =====================================================================
# SECTION 6 - timetable + registration desk: course offerings and enrollments.
# Every module RUNS once per term (40 modules x 5 terms = 200 offerings).
# Each student takes 4 DISTINCT modules per term with a program-affine
# preference: an own-department module weighs 3x a random one, on top of a
# fixed per-module popularity. Per ENROLLMENT we also draw an affinity
# multiplier N(1,0.15) (+0.12 if the module is from the student's own
# department) because not every course suits every student.
# =====================================================================

from datetime import timedelta

from gen.config import DEPTS
from gen.rng import clip, rf, rgauss, rint, roll_weighted_sample, rpick


def build_offerings(modules, terms, instructors):
    offerings = []
    dept_instructors = {d: [ins for ins in instructors if ins["department"] == d]
                        for d in DEPTS}
    for term in terms:
        for m in modules:
            ins = rpick(dept_instructors[m["department"]])
            offerings.append({"offering_id": "O%03d" % (len(offerings) + 1),
                              "module_code": m["module_code"], "module": m,
                              "term": term, "start": term["start"],
                              "lectures": [], "assessments": [], "roster": [],
                              "instructor_id": ins["instructor_id"]})
    return offerings


def build_enrollments(students, offerings, terms):
    """Registration desk: 4 distinct modules per student per term.
    Also records (a) registered_on = term start minus 0..3 days, (b) a
    per-enrollment affinity, (c) the withdrawal decision: the bottom ~8% by
    engagement carry a real drop risk (engagement drives early-warning).
    Withdrawn students stop attending/submitting/clicking AFTER the drop
    week; final_result is written later, in the outcomes section."""
    modules_sorted = sorted({o["module_code"]: o["module"] for o in offerings}.values(),
                            key=lambda m: m["index"])
    mod_index = {m["module_code"]: i for i, m in enumerate(modules_sorted)}
    offerings_by_term = {t["term_id"]: [] for t in terms}
    for o in offerings:
        offerings_by_term[o["term"]["term_id"]].append(o)
    offerings_by_term = {t["term_id"]: [] for t in terms}
    for o in offerings:
        offerings_by_term[o["term"]["term_id"]].append(o)

    # withdrawal-prone students = bottom ~8% by engagement (the construct ENGINES
    # the story: low engagement predicts the drop).
    ranked = sorted(students, key=lambda s: s["engagement"])
    prone_ids = {s["student_id"] for s in ranked[:max(1, int(0.08 * len(students)))]}

    enrollments = []
    for term in terms:
        cand = sorted(offerings_by_term[term["term_id"]],
                      key=lambda o: o["module"]["index"])
        codes = [o["module_code"] for o in cand]
        cand_by_code = {o["module_code"]: o for o in cand}
        base_w = [o["module"]["popularity"] for o in cand]
        for s in students:
            # preference: 3x weight if the module's department == student's program
            weights = [base_w[i] * (3.0 if cand[i]["module"]["department"] == s["dept"] else 1.0)
                       for i in range(len(cand))]
            chosen = sorted(roll_weighted_sample(codes, weights, 4),
                            key=mod_index.get)
            for code in chosen:
                off = cand_by_code[code]
                affinity = clip(rgauss(1.0, 0.15), 0.60, 1.45)
                if off["module"]["department"] == s["dept"]:
                    affinity += 0.12
                reg = term["start"] - timedelta(days=rint(0, 3))
                drop_week = 0
                if s["student_id"] in prone_ids and rf() < 0.25 :
                    # decide to drop at some week 3..10; the CURRENT term can
                    # only drop up to week 8 (the observed-as-of week).
                    drop_week = rint(3, 8 if term["is_current"] else 10)
                enr = {"enrollment_id": "E%06d" % (len(enrollments) + 1),
                       "student_id": s["student_id"], "offering_id": off["offering_id"],
                       "registered_on": reg.isoformat(),
                       "unregistered_on": None, "final_result": None,
                       "term": term, "student": s, "offering": off,
                       "affinity": round(affinity, 4), "drop_week": drop_week,
                       "scores": []}   # (weight, score) pooled at outcome time
                enr["absent_p"] = clip(0.18 - 0.14 * s["commitment"]
                                       + s["commute_minutes"] / 600.0, 0.02, 0.55)
                enr["late_p"] = clip(0.09 - 0.05 * s["commitment"]
                                     + s["commute_minutes"] / 900.0, 0.005, 0.25)
                # absence rises with commute (contextual realism, SCHEMA law)
                enrollments.append(enr)
                off["roster"].append(enr)
    return enrollments
