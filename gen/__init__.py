#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_data - MyCampus CLEAN data generator (AMS 1910 project).

Builds the pristine synthetic world of SCHEMA.md (frozen 2026-11-05):
12 CSV tables in data/clean/ + data/context.json (the "as-of" metadata)
+ data/ground_truth.json (the hidden true world: student ability/engagement/
commitment, per-enrollment expected outcomes, sleep aggregates).

Design rules (from SCHEMA.md):
  * one table = one office's form; each column exists for an analysis need.
  * all randomness flows from ONE deterministic stream (seed "MyCampus"; a
    str seed is hashed via SHA-512, version=2, so runs stay byte-identical).
  * plain Python 3 stdlib only - csv, random, datetime, json, os, math.

Run:  python3 generate_data.py [--scale small|full] [--out data]

Package layout (one file per SECTION of the original generator):
  config.py      - SECTION 1  all knobs: seed, scales, calendar, blueprint,
                                frozen headers, name/region/wellbeing laws
  rng.py         - SECTION 2  the tiny RNG helpers over the ONE stream
  names.py       - SECTION 3  embedded first/surname lists + de-duplication
  reference.py   - SECTION 4  terms, modules, instructors
  students.py    - SECTION 5  the student registry (hidden constructs)
  offerings.py   - SECTION 6  course offerings + enrollments
  sessions.py    - SECTION 7  lectures + attendance
  grades.py      - SECTION 8  assessments + submissions
  activity.py    - SECTION 9  VLE click log
  wellbeing.py   - SECTION 10 health-app diary
  outcomes.py    - SECTION 11 final results (registrar office)
  writers.py     - SECTION 12 small tables, context.json, ground_truth.json
  invariants.py  - SECTION 13 fail-loudly checks
  cli.py         - SECTION 14 main(): argparse + orchestration
"""
