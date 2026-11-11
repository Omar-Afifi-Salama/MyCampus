#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clean_data.py — AMS 1910 · MyCampus · messy → cleaned pipeline (ONE file).

[Package note: the single-file pipeline was split verbatim into the
`cleaning/` package (common/load/repair/dedupe/units/missing/outliers/
report/cli); repo-root clean_data.py is a thin wrapper around
cleaning.cli.main. The text below is the original single-file header,
kept verbatim as defense material.]

Takes the 12 frozen-schema CSVs from --in (default data/messy), applies the
twelve "mess plan" repairs described in SCHEMA.md (blocks 1-12, mirrored by the
stage map S1..S10 plus S4b/S4c), and writes 12 byte-exact-header CSVs to --out (default
data/cleaned) plus data/cleaning_report.json. The report honest-ups the
surgery: per-stage counts, invariants (headers / PKs / FKs / inputs untouched)
and a "recovery" scorecard — the ONLY place that is allowed to peek at
data/injections_log.json (the grading key).

How to defend this file (plain statement of the rules used):
  * Headers are a byte-exact contract; every written CSV starts with them.
  * Empty cell == NULL. Booleans lowercase true/false. Dates ISO YYYY-MM-DD.
  * DuckDB does the heavy lifting (activity/attendance/submissions are millions
    of rows) over ALL-VARCHAR raw reads; stdlib csv writes the outputs.
    No pandas / numpy anywhere.
  * Deterministic: no wall clock, no unseeded randomness (a fully-specified
    sort breaks every tie), JSON keys sorted. Re-running on the same input
    yields byte-identical outputs (md5) — the report proves it.
   * Seed lineage: the generator runs on random.Random("MyCampus") and
     the mess layer on random.Random("MyCampus-messy"). This package
     needs NO RNG stream of its own — every rule is fully specified
     (frequency-inferred mappings, lowest-id tie-breaks), so the
     "MyCampus-clean" story is the determinism itself; re-running is
     the replay.
  * The cleaning logic NEVER reads injections_log.json; only the report
    builder does, and only to quantify recovery.

Stage map (one function per stage, named after the mess-plan block):
  S0 load      — register 12 ALL-VARCHAR DuckDB raw views, assert headers
  S1 labels    — gender / region spelling chaos → canonical (freq-inferred)
  S2 garbage   - "", "n/a", "-", "NULL" (case-insensitive) → NULL, counted
  S3 EU dates  — DD/MM/YYYY detected (day>12 evidence) and rewritten ISO
  S4 ranges    — prior_gpa>4, stress/mood outside 1-5, score>100 or <0 → NULL
                 (score 0 STAYS: impossible 999 is a defect, 0 is a real tail)
  S4b weights  — per offering Σ weight_pct ≠ 100 → rescale ×100/Σ
                  (largest-remainder rounding to integer precision),
                  back to exactly 100
  S4c backdated— submissions dated BEFORE their assessment's due date
                  (term start + 7*(week_due-1) + 4 days) are impossible
                  → row dropped
  S5 dupes     — activity exact grain dupes (keep lowest activity_id);
                 submissions conflicts (see the stated rule); student-level
                 duplicate persons merged to lowest id (FKs re-pointed first)
  S6 orphans   — attendance/submissions rows pointing at missing parents
  S7 units     — wellbeing sleep recorded in minutes (>24) → /60, round 2;
                 sleep still >16 after the fix is implausible → NULL
  S8 offset    — device-A sleep systematic error: estimate WITHOUT ground
                 truth by comparing device A vs B on the SAME calendar days
                 (matched day set, so weekday+opt-in cohort are matched);
                 subtract the estimate from device-A rows (|est|<0.2h = noise)
  S9 missing   — MNAR/MAR/MCAR treatments:
                 · submissions.score is MNAR → never imputed (selection is
                   reported, not hidden behind synthetic numbers)
                 · students.imd_band is MAR (missing by commute) → mode within
                   the same region; honesty row kept for un-fillable cells
                 · wellbeing sleep/stress/mood (mostly MCAR) → temporal median
                   ±5 days of the same student, fallback student median
                 · active_minutes gaps on device B → student median
                 · activity clicks garbage → student-week median, fallback
                   student median
  S10 outliers — bot bursts (collective, ≥2 days ≥20× trailing-7-day median
                 in one ISO week → rows REMOVED: a bot is not the student);
                 reading-week contextual anomaly flagged in the report only
                 (data left untouched); point outliers already handled in S4.

CLI:
  python3 clean_data.py [--in DIR] [--out DIR] [--report FILE] [--scale small|full]
  (--scale is accepted and documented: cleaning logic is scale-independent;
   it exists only to mirror the generator's scale vocabulary.)
"""
