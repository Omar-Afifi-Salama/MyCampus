"""Blocks 6-7: the device-A systematic offset and the unit chaos."""

from __future__ import annotations

import json

from . import state
from .state import (
    add_entry,
    as_num,
    build_week_lookup,
    column_index,
    pct_count,
    plant,
    sample_rows,
)

# --------------------------------------------------------------------------
# BLOCK 6 -- SYSTEMATIC ERROR (wellbeing; the ONLY whole-group change)
# --------------------------------------------------------------------------
# Story: every student whose diary runs on device 'A' silently reports sleep
# 0.7h too high -- a calibration bug nobody noticed. The point of this block:
# it corrupts ALL of a group, not a random sample, so a per-row fix is wrong;
# the cleaner must DETECT the device-A group and shift it back by 0.7h.
# Logged as ONE group entry. Its 'original' holds the pristine per-(term-week,
# gender) mean sleep of device-A rows, computed BEFORE offsetting, so the
# cleaner can prove the drift instead of just guessing.
# --------------------------------------------------------------------------

def block6_systematic_error():
    well = state.state.get("wellbeing")
    if not well or well["n_orig"] == 0:
        return
    device_idx = column_index("wellbeing", "device")
    sleep_idx = column_index("wellbeing", "sleep_hours")
    weeks = build_week_lookup()
    if not weeks:
        return
    # gender comes from the students table; use the PRISTINE registry so any
    # earlier label chaos cannot pollute the group-mean baseline.
    gender_of = {}
    students = state.pristine.get("students") or state.state["students"]["rows"]
    if "students" in state.state:
        pid = column_index("students", "student_id")
        gid = column_index("students", "gender")
        for row in students:
            gender_of[str(row[pid])] = str(row[gid])

    a_rows = [
        i for i in range(well["n_orig"])
        if str(well["rows"][i][device_idx]).strip() == "A"
    ]
    if not a_rows:
        return

    # -- BEFORE offsetting: pristine per-(term-week, gender) mean sleep ------
    sums, counts = {}, {}
    for i in a_rows:
        row = state.pristine["wellbeing"][i] if "wellbeing" in state.pristine else well["rows"][i]
        sleep_value = as_num(row[sleep_idx])
        if sleep_value is None:
            continue
        student_id = str(row[column_index("wellbeing", "student_id")])
        lookup = weeks.get(str(row[column_index("wellbeing", "date")]))
        gender = gender_of.get(student_id)
        if lookup is None or gender is None:
            continue
        mean_key = f"{lookup[0]}:w{lookup[1]}|{gender}"
        sums[mean_key] = sums.get(mean_key, 0.0) + sleep_value
        counts[mean_key] = counts.get(mean_key, 0) + 1
    means = {k: round(sums[k] / counts[k], 3) for k in sorted(sums)}

    # -- the silent group offset --------------------------------------------
    for i in a_rows:
        current = as_num(well["rows"][i][sleep_idx])
        if current is None:
            continue
        shifted = round(current + 0.7, 2)
        well["rows"][i][sleep_idx] = f"{shifted:g}"
    state.touched.add("wellbeing")

    add_entry(
        6, "device-a-offset", "wellbeing", "device==A", "sleep_hours",
        "pristine_mean_per_week:" + json.dumps(means, separators=(",", ":")),
        "+0.7",
        note=(
            f"every device=='A' row shifted +0.7h "
            f"({len(a_rows)} rows); means computed BEFORE offsetting, "
            "keyed term:termweek|gender from the pristine diary + registry"
        ),
    )


# --------------------------------------------------------------------------
# BLOCK 7 -- UNIT CHAOS (wellbeing)
# --------------------------------------------------------------------------
# Story: mid-term the app updated and a few diaries started recording sleep
# in MINUTES. The column text is unchanged; only the unit silently is.
# Quantity: ~0.8% of wellbeing rows; we prefer device-B rows so the unit
# error does not sit on top of the block-6 device-A offset (two faults on one
# cell would blur both lessons).
# --------------------------------------------------------------------------

def block7_unit_chaos():
    well = state.state.get("wellbeing")
    if not well or well["n_orig"] == 0:
        return
    device_idx = column_index("wellbeing", "device")
    sleep_idx = column_index("wellbeing", "sleep_hours")
    b_rows = [
        i for i in range(well["n_orig"])
        if str(well["rows"][i][device_idx]).strip() == "B"
    ]
    pool = b_rows or list(range(well["n_orig"]))   # fallback keeps coverage
    k = pct_count(well["n_orig"], 0.008)
    for i in sample_rows(len(pool), min(k, len(pool))):
        target = pool[i]
        sleep_value = as_num(well["rows"][target][sleep_idx])
        if sleep_value is None or abs(sleep_value) > 24:
            continue   # not plausibly hours; skip (or already corrupted)
        minutes = sleep_value * 60.0
        planted = str(int(minutes)) if float(minutes).is_integer() else f"{minutes:.1f}"
        plant(
            "wellbeing", target, "sleep_hours", planted, 7, "hours-as-minutes",
            note=f"{sleep_value:g} hours recorded as minutes (x60)",
        )
