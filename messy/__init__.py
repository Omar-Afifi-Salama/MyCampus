"""messy -- the IMPERFECTION LAYER for the MyCampus synthetic dataset.

Reads pristine CSVs from  <in>/clean/*.csv  (headers frozen in SCHEMA.md),
byte-copies them to  <out>/messy/*.csv, then PLANTS twelve kinds of realistic
mess, logging every planted change to  <out>/injections_log.json.

The log is the GRADING KEY: a later cleaner (clean_data.py) goes messy ->
cleaned and must recover what we planted here. This package therefore never
touches anything inside data/clean/ (md5+mtime snapshot verified).

Run (via the thin launcher make_messy.py at the repo root):
    python3 make_messy.py --scale full --in data        # real run
    python3 make_messy.py --scale small                 # same logic, smaller floors
    python3 make_messy.py --selftest                    # built-in micro-data test, no leftovers

Determinism: one shared random.Random("MyCampus-messy"); generated_at is pinned
to 2026-11-05. Python 3.12 standard library only.

THE 12 BLOCKS (one visible section each, numbered 1-12, same order as run):

  1  label chaos        students.gender written as F/Female/female/M/Male/male/NB;
                        region spelled 3 ways per region value
  2  impossible values  prior_gpa in 4.3-6.9 (scale is 0-4); stress_level 0/6/7
  3  garbage cells      "", "n/a", "-", "NULL" dropped into scattered cells
                        of students, modules, activity
  4  EU-format dates    DD/MM/YYYY in submissions.submitted_on (~2%) and
                        lectures.date (~1.5%)  -- terms has only 5 rows, so the
                        EU-date lesson lives on submissions + lectures instead
  5  duplicates         activity exact duplicate rows (new activity_id) and
                        submissions conflicting duplicates (same
                        assessment_id+student_id, different score)
  6  systematic error   EVERY wellbeing row with device=='A' gets sleep_hours
                        +0.7h -- the whole group drifts silently
  7  unit chaos         a few wellbeing rows record sleep_hours in MINUTES
                        (value*60) -- the 'app updated' story
  8  missing cells      8a MCAR blanks in wellbeing;
                        8b MAR: imd_band blanked depending on
                        campus_resident/commute, active_minutes blanked when
                        device=='B'; 8c MNAR: low submissions scores vanish
                        with p = sigmoid((55 - score)/6)
  9  outliers           point (score 0 and impossible 999), collective
                        (bot bursts: some students' heaviest exam week days
                        jump to 20000-40000 clicks), contextual (one offering's
                        reading-week activity inflated ~8x)
  10 orphan FKs          attendance -> non-existent lecture_id; submissions ->
                        non-existent assessment_id (999999 + i)
  11 weight sums break   4 completed-term offerings whose assessment weights
                        no longer sum to 100 (FINAL exam 20 -> 12, so the
                        vector sums to 92) -- logged as ONE per-offering
                        entry with the per-item weight maps as JSON
  12 backdated submissions  ~40 completed-term submissions re-dated 10 days
                        BEFORE their assessment's due-week start (due =
                        term start + 7*(week_due-1) + 4, the generator's
                        Friday convention) -- impossible date sequence

Design notes (decisions made where SCHEMA/instructions left room):
- "--scale" does NOT switch logic; quantities for most blocks are computed as
  percentages of rows (with a floor of 1) so a tiny fixture still fires every
  block while the full run lands near the agreed full-scale counts.
- Garbage cells (block 3) never hit primary/foreign-key columns, so the
  orphan-FK lesson (block 10) stays the ONLY place join keys break.
- The +0.7 systematic offset (block 6) is logged as ONE group entry
  (key="device==A") whose 'original' carries the pristine per-(term-week,
  gender) mean sleep of device-A students, computed BEFORE offsetting.
- "original" in every log entry is the PRISTINE value (from a pristine
  snapshot for the small tables). For activity/attendance/submissions-row
  fields no snapshot is kept (they are huge); those fields are guaranteed
  FIRST-TOUCH pristine by block ordering (see original_value()).
- Duplicates are logged with BOTH row keys (source + inserted row id).

Package layout (each file <= ~300 lines):
- state.py    shared mutable state, constants, primitive helpers, I/O primitives
- log.py      injections_log.json writer + reconciliation + output verification
- blocks_a.py blocks 1-4 (label chaos, impossible values, garbage, EU dates)
- blocks_b.py block 5   (duplicates)
- blocks_c.py blocks 6-7 (device-A systematic offset, unit chaos)
- blocks_d.py block 8   (MCAR/MAR/MNAR missingness, incl. the sigmoid)
- blocks_e.py blocks 9-10 (outliers + orphan FKs)
- blocks_f.py blocks 11-12 (weight sums break + backdated submissions)
- cli.py      run_pipeline, the tiny-fixture selftest, argparse main
"""
