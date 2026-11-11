"""Pipeline orchestration: run_pipeline, the tiny-fixture selftest, argparse main."""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import tempfile
from datetime import date

from . import state
from .blocks_a import block1_label_chaos, block2_impossible_values, block3_garbage_cells, block4_eu_dates
from .blocks_b import block5_duplicates
from .blocks_c import block6_systematic_error, block7_unit_chaos
from .blocks_d import block8_missing_cells
from .blocks_e import block10_orphan_fks, block9_outliers
from .blocks_f import block11_weight_sums, block12_backdated_submissions
from .log import verify_outputs, write_log


# --------------------------------------------------------------------------
# Pipeline
# --------------------------------------------------------------------------

def run_pipeline(in_dir, out_dir, scale, verbose=True):
    """Copy clean -> messy, plant blocks 1-12, write the log, verify everything.

    Returns True on success, False when the clean layer is missing (we NEVER
    invent clean data ourselves)."""
    state.reset_state()
    state.active_scale = scale

    clean_dir = os.path.join(in_dir, "clean")
    messy_dir = os.path.join(out_dir, "messy")
    log_path = os.path.join(out_dir, "injections_log.json")

    if not os.path.isdir(clean_dir) or not os.listdir(clean_dir):
        print(f"[make_messy] {clean_dir}/ not found or empty -- stopping.")
        print("[make_messy] I do NOT create clean data myself; re-run after the generator finishes.")
        return False

    # 1) byte-copy pristine -> messy (start from a clean slate every run)
    os.makedirs(out_dir, exist_ok=True)
    if os.path.isdir(messy_dir):
        shutil.rmtree(messy_dir)
    shutil.copytree(clean_dir, messy_dir)

    # 2) prove we can prove: fingerprint the clean files
    clean_before = state.fingerprint_csv_files(clean_dir)

    # 3) load the messy copies into memory
    for table in state.TABLES:
        table_state = state.read_table(os.path.join(messy_dir, table + ".csv"))
        if table_state is None:
            if verbose:
                print(f"[make_messy] (table missing, block will skip: {table})")
            continue
        if table_state["header"] != state.FROZEN_HEADERS[table].split(","):
            raise AssertionError(
                f"frozen header violation in {table}: "
                f"{table_state['header']!r} != frozen"
            )
        state.state[table] = table_state
    state.pristine = {
        t: [list(row) for row in state.state[t]["rows"]] for t in state.PRISTINE_KEEP if t in state.state
    }

    # 4) plant blocks 1-12, in order, one section each
    block1_label_chaos()
    block2_impossible_values()
    block3_garbage_cells()
    block4_eu_dates()
    inserted = block5_duplicates()
    block6_systematic_error()
    block7_unit_chaos()
    block8_missing_cells()
    block9_outliers()
    block10_orphan_fks()
    block11_weight_sums()
    block12_backdated_submissions()

    # 5) rewrite ONLY the tables we actually touched (byte copies stay bytes)
    for table in sorted(state.touched):
        state.write_table(table, messy_dir)

    # 6) the grading key
    write_log(log_path, clean_dir, messy_dir)

    # 7) invariants -- fail loudly, never silently ship a broken mess layer
    verify_outputs(in_dir, out_dir, clean_before, inserted)

    if verbose:
        print(f"[make_messy] scale={state.active_scale}  planted={len(state.problems)} entries")
        for block in sorted(state.BLOCK_NAMES):
            if state.by_block.get(block):
                print(f"    block {block:>2} {state.BLOCK_NAMES[block]:<17} {state.by_block[block]:>7}")
        print(f"[make_messy] log: {log_path}")
        print(f"[make_messy] messy dir: {messy_dir}")
    return True


# --------------------------------------------------------------------------
# Built-in self test on a tiny fixture (leaves NO files behind)
# --------------------------------------------------------------------------

def build_fixture(base_dir):
    """A miniature but schema-exact My Campus: 6 students, 2 offerings,
    a shortened calendar (weeks 1,2,3 + reading week 7 included) so that
    ALL 12 blocks can fire."""
    clean_dir = os.path.join(base_dir, "clean")
    os.makedirs(clean_dir, exist_ok=True)

    def write(table, rows):
        with open(os.path.join(clean_dir, table + ".csv"), "w", newline="", encoding="utf-8") as h:
            w = csv.writer(h, lineterminator="\n")
            w.writerow(state.FROZEN_HEADERS[table].split(","))
            w.writerows(rows)

    write("students", [
        ["s01", "Ada",   "Nakamura", "F",  "2024", "BSc Data Sci", "3", "South East", "true",  "5",  "3.62"],
        ["s02", "Bilal", "Hartmann", "M",  "2024", "BSc Data Sci", "7", "London",     "false", "40", "2.95"],
        ["s03", "Chloe", "Okafor",   "F",  "2024", "BA Stats",     "2", "South East", "false", "10", "1.90"],
        ["s04", "Deven", "Ricci",    "NB", "2024", "BA Stats",     "5", "North",      "false", "30", "3.10"],
        ["s05", "Ekko",  "Silva",    "M",  "2024", "BSc Data Sci", "8", "London",     "true",  "12", "1.20"],
        ["s06", "Fenna", "Brandt",   "F",  "2024", "BA Stats",     "1", "London",     "false", "60", "3.80"],
    ])
    write("instructors", [
        ["i01", "Grace", "Tanaka", "Mathematics"],
        ["i02", "Hugo",  "Lindqvist", "Statistics"],
    ])
    write("modules", [
        ["MTH101", "Intro Algebra", "15", "Mathematics"],
        ["STA201", "Applied Stats", "10", "Statistics"],
    ])
    write("terms", [
        ["t2024a", "2024A", "2024-09-30", "2024-12-20", "false"],
        ["t2025a", "2025A", "2025-09-29", "2025-12-19", "false"],
    ])
    write("course_offerings", [
        ["of01", "MTH101", "t2024a", "i01"],
        ["of02", "STA201", "t2024a", "i02"],
    ])
    enrollments = []
    en_no = 0
    for student in [f"s{k:02d}" for k in range(1, 7)]:
        en_no += 1
        enrollments.append([f"en{en_no:04d}", student, "of01", "2024-09-30", "", "pass"])
    for student in [f"s{k:02d}" for k in range(1, 5)]:
        en_no += 1
        enrollments.append([f"en{en_no:04d}", student, "of02", "2024-09-30", "", "pass"])
    write("enrollments", enrollments)

    start = date(2024, 9, 30)
    weeks_present = [1, 2, 3, 7]          # week 7 = reading week, present here
    lectures, lectures_of01 = [], []
    ln = 0
    for offering in ("of01", "of02"):
        for wk in weeks_present:
            for day_off, sess in ((0, "lecture"), (2, "lab")):
                ln += 1
                d = start.toordinal() + (wk - 1) * 7 + day_off
                dust = date.fromordinal(d).isoformat()
                lectures.append([f"lec{ln:03d}", offering, str(wk), dust, sess])
                if offering == "of01":
                    lectures_of01.append(f"lec{ln:03d}")
    write("lectures", lectures)

    attend = []
    at_no = 0
    for student in [f"s{k:02d}" for k in range(1, 7)]:
        for lec in lectures_of01:
            at_no += 1
            attend.append([f"at{at_no:04d}", lec, student,
                           state.rng.choice(["present", "late", "absent"])])
    write("attendance", attend)

    # weeks 2 and 3 both carry graded items -> week 3 is the 'heaviest week'
    write("assessments", [
        ["as01", "of01", "quiz",      "1", "10", "2",  "100"],
        ["as02", "of01", "assignment", "1", "10", "3",  "100"],
        ["as03", "of01", "quiz",      "2", "10", "3",  "100"],
        ["as04", "of01", "exam",      "1", "20", "12", "100"],
        ["as05", "of02", "quiz",      "1", "10", "2",  "100"],
        ["as06", "of02", "assignment", "1", "10", "3",  "100"],
    ])

    base_ability = {"s01": 88, "s02": 66, "s03": 45, "s04": 60, "s05": 25, "s06": 80}
    submissions = []
    sub_no = 0
    item_no = {}
    for assess, offering in (("as01", "of01"), ("as02", "of01"), ("as03", "of01"), ("as04", "of01")):
        for student in [f"s{k:02d}" for k in range(1, 7)]:
            sub_no += 1
            item_no[assess] = item_no.get(assess, 0) + 11
            wk_day = {"as01": 2, "as02": 2, "as03": 3, "as04": 3}[assess]
            submitted = start.toordinal() + (wk_day - 1) * 7 + 3
            score = max(2, min(98, base_ability[student] + item_no[assess]))
            submissions.append([f"su{sub_no:03d}", assess, student,
                                date.fromordinal(submitted).isoformat(), str(score)])
    for assess in ("as05", "as06"):
        for student in [f"s{k:02d}" for k in range(1, 5)]:
            sub_no += 1
            item_no[assess] = item_no.get(assess, 0) + 11
            wk_day = 2 if assess == "as05" else 3
            submitted = start.toordinal() + (wk_day - 1) * 7 + 3
            score = max(2, min(98, base_ability[student] + item_no[assess]))
            submissions.append([f"su{sub_no:03d}", assess, student,
                                date.fromordinal(submitted).isoformat(), str(score)])
    write("submissions", submissions)

    # 6 x 2 offerings x (weeks 1,2,3,7 x Mon/Thu) activity rows
    activity = []
    act_no = 0
    enrolled = {"of01": [f"s{k:02d}" for k in range(1, 7)],
                "of02": [f"s{k:02d}" for k in range(1, 5)]}
    for offering in ("of01", "of02"):
        for student in enrolled[offering]:
            for wk in weeks_present:
                for day_off in (0, 3):
                    act_no += 1
                    d = start.toordinal() + (wk - 1) * 7 + day_off
                    clicks = 10 + (act_no * 7 + int(student[1:]) * 13) % 180
                    activity.append([f"ac{act_no:04d}", offering, student,
                                     date.fromordinal(d).isoformat(), str(clicks)])
    write("activity", activity)

    # diary: all 6 students opt in; s01-s03 device A, s04-s06 device B
    wellbeing = []
    for student in [f"s{k:02d}" for k in range(1, 7)]:
        device = "A" if int(student[1:]) <= 3 else "B"
        for wk in weeks_present:
            for day_off in (0, 3):
                d = start.toordinal() + (wk - 1) * 7 + day_off
                day_index = wk * 10 + day_off + int(student[1:])
                wellbeing.append([
                    student,
                    date.fromordinal(d).isoformat(),
                    f"{6 + (day_index % 25) / 10.0:.1f}",
                    str((day_index % 5) + 1),
                    str(5 - (day_index % 4)),
                    str(20 + (day_index * 3) % 80),
                    device,
                ])
    write("wellbeing", wellbeing)

    return clean_dir


def selftest():
    """Build a tiny fixture in the OS temp dir, run the FULL pipeline at
    small scale, assert all 12 blocks fired and the log is sound, then
    delete everything."""
    temp_root = "/tmp/user/1000/opencode" if os.path.isdir("/tmp/user/1000/opencode") else None
    base = tempfile.mkdtemp(prefix="make_messy_fixture_", dir=temp_root)
    try:
        clean_dir = build_fixture(base)
        ok = run_pipeline(base, base, "small")
        assert ok, "selftest pipeline failed"

        log_path = os.path.join(base, "injections_log.json")
        with open(log_path, encoding="utf-8") as handle:
            document = json.load(handle)          # complete, valid JSON
        summary = document["summary"]["by_block"]
        missing = [str(b) for b in sorted(state.BLOCK_NAMES) if summary[str(b)]["count"] < 1]
        assert not missing, f"blocks that did not fire on the fixture: {missing}"
        assert document["summary"]["total"] == len(document["problems"])

        # a spot check the plan calls out: the device-A entry is ONE group row
        offset_entries = [p for p in document["problems"] if p["block"] == 6]
        assert len(offset_entries) == 1 and offset_entries[0]["key"] == "device==A"
        assert offset_entries[0]["original"].startswith("pristine_mean_per_week:")

        duplicates = [p for p in document["problems"] if p["block"] == 5]
        for entry in duplicates:
            assert "source_key=" in entry["_note"] and "duplicate_key=" in entry["_note"]

        print("[selftest] PASS -- all 12 blocks fired on the fixture")
        for block in sorted(state.BLOCK_NAMES):
            print(f"    block {block:>2} {state.BLOCK_NAMES[block]:<17} {summary[str(block)]['count']:>5}")
        total = document["summary"]["total"]
        print(f"[selftest] problems logged: {total}")
        return True
    finally:
        shutil.rmtree(base, ignore_errors=True)


# --------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description="Plant the messy layer (see module docstring).")
    parser.add_argument("--scale", choices=["small", "full"], default="full",
                        help="label of the run; quantities are percentage-based either way")
    parser.add_argument("--in", dest="in_dir", default="data",
                        help="directory that contains clean/ (default: data)")
    parser.add_argument("--out", dest="out_dir", default="data",
                        help="directory to write messy/ + injections_log.json (default: data)")
    parser.add_argument("--selftest", action="store_true",
                        help="run the built-in tiny-fixture test and exit (no repo files touched)")
    args = parser.parse_args(argv)

    if args.selftest:
        selftest()
        return 0
    return 0 if run_pipeline(args.in_dir, args.out_dir, args.scale) else 2
