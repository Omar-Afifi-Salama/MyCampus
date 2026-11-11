# =====================================================================
# SECTION 14 - main(): orchestration, from an empty page to a checked world.
# =====================================================================

import argparse
import json
import os
import random
import sys
import time

# Make the package importable when this file is run directly
# (python3 gen/cli.py --help), not only via `python3 generate_data.py`.
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from gen import rng
from gen.activity import write_activity
from gen.config import SEED, SCALES
from gen.grades import build_assessments, write_assessments, write_submissions
from gen.invariants import check_invariants
from gen.offerings import build_enrollments, build_offerings
from gen.outcomes import synthesize_outcomes, write_enrollments
from gen.reference import build_instructors, build_modules, build_terms
from gen.sessions import build_lectures, write_lectures_and_attendance
from gen.students import build_students
from gen.wellbeing import pick_wellbeing_cohort, write_wellbeing
from gen.writers import build_context, build_ground_truth, write_small_tables


def main(argv=None):
    ap = argparse.ArgumentParser(description="MyCampus CLEAN data generator")
    ap.add_argument("--scale", choices=("small", "full"), default="full")
    ap.add_argument("--out", default="data")
    args = ap.parse_args(argv)
    cfg = SCALES[args.scale]
    t0 = time.time()
    rng.RNG = random.Random(SEED)            # ONE stream, fresh per run

    clean_dir = os.path.join(args.out, "clean")
    os.makedirs(clean_dir, exist_ok=True)
    stats = {"scale": args.scale}

    terms = build_terms(cfg["terms"])                      # SECTION 4
    modules = build_modules(cfg["modules"])
    instructors = build_instructors(cfg["instructors"])
    students = build_students(cfg["students"], modules)    # SECTION 5
    offerings = build_offerings(modules, terms, instructors)   # SECTION 6
    enrollments = build_enrollments(students, offerings, terms)
    build_lectures(offerings)                              # SECTION 7
    build_assessments(offerings)                           # SECTION 8
    stats["n_offerings"] = len(offerings)

    write_small_tables(clean_dir, students, instructors, modules, terms,
                       offerings)                          # SECTION 12
    write_lectures_and_attendance(clean_dir, offerings, stats)
    write_assessments(clean_dir, offerings)
    write_submissions(clean_dir, offerings, stats)
    write_activity(clean_dir, offerings, stats)            # SECTION 9
    cohort = pick_wellbeing_cohort(students, cfg["wellbeing"])  # SECTION 10
    write_wellbeing(clean_dir, enrollments, terms, cohort, stats)
    synthesize_outcomes(enrollments, stats)                # SECTION 11
    write_enrollments(clean_dir, enrollments)

    context, today = build_context(terms)                  # SECTION 12
    with open(os.path.join(args.out, "context.json"), "w") as fh:
        json.dump(context, fh, indent=2)
    gt = build_ground_truth(students, enrollments, stats, terms, cohort, today)
    with open(os.path.join(args.out, "ground_truth.json"), "w") as fh:
        json.dump(gt, fh, separators=(",", ":"))

    check_invariants(clean_dir, offerings, enrollments, terms, stats,
                     args.scale)
    dt = time.time() - t0
    print("scale=%s today=%s current_term=%s (%.1fs)" %
          (args.scale, context["today"], context["current_term"], dt))
    print("rows: students=%d instructors=%d modules=%d terms=%d "
          "offerings=%d enrollments=%d lectures=%d attendance=%d "
          "assessments=%d submissions=%d activity=%d wellbeing=%d" %
          (len(students), len(instructors), len(modules), len(terms),
           len(offerings), len(enrollments),
           sum(len(o["lectures"]) for o in offerings),
           stats["attendance_rows"], len(offerings) * 9,
           stats["submissions_rows"], stats["activity_rows"],
           stats["wellbeing_rows"]))
    print("spot means: prior_gpa=%.3f engagement=%.3f attendance_rate=%.3f "
          "score(past)=%.2f clicks/row=%.2f grades=%s"
          % (sum(s["prior_gpa"] for s in students) / len(students),
             sum(s["engagement"] for s in students) / len(students),
             stats["attendance_rate"], stats["mean_score_past"],
             stats["mean_clicks"], stats["grade_counts"]))


if __name__ == "__main__":
    main()
