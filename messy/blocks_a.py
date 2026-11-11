"""Blocks 1-4: label chaos, impossible values, garbage cells, EU-format dates."""

from __future__ import annotations

from . import state
from .state import as_num, column_index, pct_count, plant, sample_rows

GARBAGE_TOKENS = ["", "n/a", "-", "NULL"]

# The block-1 gender story: the SAME person, three spellings. 'NB' has no
# variant on the agreed list, so only F/M rows are re-spelled.
GENDER_VARIANTS = {
    "F": ["Female", "female", "F"],
    "M": ["Male", "male", "M"],
    "N": ["NB"],            # only reached when the clean value is already NB
}

# Columns block 3 never garbles: keys must survive, otherwise block 10's
# orphan-FK lesson would be drowned in broken joins.
GARBAGE_EXCLUDE = {
    "students": ["student_id"],
    "modules": ["module_code"],
    "activity": ["activity_id", "offering_id", "student_id"],
}

# --------------------------------------------------------------------------
# BLOCK 1 -- LABEL CHAOS (validity/consistency: students)
# --------------------------------------------------------------------------
# Story: the registry office lets people type their own gender and region, so
# one student is 'F', another 'Female', a third 'female' -- same person-type,
# three strings. Region spellings drift the same way.
# Quantity: ~3% of student rows re-spelled for gender, ~3% for region.
# --------------------------------------------------------------------------

def region_variants(value):
    """Three deterministic spellings of a region value."""
    v = str(value).strip()
    return [v.lower(), v.upper(), v.title().replace(" ", "-")]


def block1_label_chaos():
    students = state.state.get("students")
    if not students or students["n_orig"] == 0:
        return
    rows = students["rows"]
    span = students["n_orig"]
    gi = column_index("students", "gender")
    ri = column_index("students", "region")

    # gender: pick a few students, rewrite their gender into another allowed
    # spelling OF THE SAME gender family.
    for i in sample_rows(span, pct_count(span, 0.03)):
        g = rows[i][gi].strip()
        family = g[:1].upper()
        variants = GENDER_VARIANTS.get(family)
        if not variants:
            continue
        choices = [v for v in variants if v != g] or [variants[0]]
        plant(
            "students", i, "gender", state.rng.choice(choices), 1,
            "gender-variant",
            note=f"'{g}' re-spelled; same person, different label",
        )

    # region: three spellings per region value; plant one that differs.
    for i in sample_rows(span, pct_count(span, 0.03)):
        r = rows[i][ri].strip()
        if r == "":
            continue
        choices = [v for v in region_variants(r) if v != r]
        if not choices:
            continue
        plant(
            "students", i, "region", state.rng.choice(choices), 1,
            "region-spelling",
            note=f"'{r}' written another way; same region",
        )


# --------------------------------------------------------------------------
# BLOCK 2 -- IMPOSSIBLE VALUES (validity: students, wellbeing)
# --------------------------------------------------------------------------
# Story: someone typed the GPA on a foreign 7-point scale, and the wellbeing
# app glitched a couple of stress dials outside the 1-5 dial.
# Quantity: ~13 students on 2000 -> 0.65% of student rows; stress 0/6/7 on
# ~0.5% of wellbeing rows.
# --------------------------------------------------------------------------

def block2_impossible_values():
    students = state.state.get("students")
    if students and students["n_orig"]:
        rows = students["rows"]
        pi = column_index("students", "prior_gpa")
        # only rows whose prior_gpa is currently a real number
        candidates = [
            i for i in range(students["n_orig"]) if as_num(rows[i][pi]) is not None
        ]
        k = pct_count(students["n_orig"], 13 / 2000.0)  # ~0.65% ~ 13 students
        for i in sample_rows(len(candidates), min(k, len(candidates))):
            target = candidates[i]
            plant(
                "students", target, "prior_gpa",
                f"{state.rng.uniform(4.3, 6.9):.2f}", 2, "prior_gpa-over-4",
                note="scale is 0-4; looks like a 7-point-scale value",
            )

    well = state.state.get("wellbeing")
    if well and well["n_orig"]:
        rows = well["rows"]
        si = column_index("wellbeing", "stress_level")
        k = pct_count(well["n_orig"], 0.005)
        for i in sample_rows(well["n_orig"], k):
            plant(
                "wellbeing", i, "stress_level", str(state.rng.choice([0, 6, 7])), 2,
                "stress-outside-dial",
                note="stress dial is 1-5; app glitch",
            )


# --------------------------------------------------------------------------
# BLOCK 3 -- GARBAGE CELLS (validity: scattered students/modules/activity)
# --------------------------------------------------------------------------
# Story: imports and hand-typed rows dropped placeholder text in live values.
# Quantity: ~0.3% of ROWS in each of students / modules / activity get one
# garbage token in a random non-key column. (0.3% of activity's 17M cells
# would be tens of thousands of broken cells; one cell per row is the
# defensible reading.)
# --------------------------------------------------------------------------

def block3_garbage_cells():
    for table in ("students", "modules", "activity"):
        table_state = state.state.get(table)
        if not table_state or table_state["n_orig"] == 0:
            continue
        allowed = [
            c for c in table_state["header"] if c not in GARBAGE_EXCLUDE.get(table, [])
        ]
        if not allowed:
            continue
        for i in sample_rows(table_state["n_orig"], pct_count(table_state["n_orig"], 0.003)):
            column = state.rng.choice(allowed)
            token = state.rng.choice(GARBAGE_TOKENS)
            plant(
                table, i, column, token, 3, "placeholder-token",
                note="placeholder text where a value should be",
            )


# --------------------------------------------------------------------------
# BLOCK 4 -- EU-FORMAT DATE STRINGS (consistency: submissions, lectures)
# --------------------------------------------------------------------------
# Story: an export wrote DD/MM/YYYY while the schema says ISO YYYY-MM-DD.
# terms has only 5 rows, so (per the mess plan note) the lecture-side dates
# come from lectures (~1.5%) and submissions (~2%) instead.
# --------------------------------------------------------------------------

def iso_to_eu(iso_value):
    parts = str(iso_value).strip().split("-")
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        return f"{parts[2]}/{parts[1]}/{parts[0]}"   # zero-padded DD/MM/YYYY
    return None


def block4_eu_dates():
    subs = state.state.get("submissions")
    if subs and subs["n_orig"]:
        di = column_index("submissions", "submitted_on")
        for i in sample_rows(subs["n_orig"], pct_count(subs["n_orig"], 0.02)):
            eu = iso_to_eu(subs["rows"][i][di])
            if eu:
                plant(
                    "submissions", i, "submitted_on", eu, 4,
                    "dd/mm/yyyy-submission",
                    note="EU date written over an ISO date",
                )
    lects = state.state.get("lectures")
    if lects and lects["n_orig"]:
        di = column_index("lectures", "date")
        for i in sample_rows(lects["n_orig"], pct_count(lects["n_orig"], 0.015)):
            eu = iso_to_eu(lects["rows"][i][di])
            if eu:
                plant(
                    "lectures", i, "date", eu, 4, "dd/mm/yyyy-lecture",
                    note="EU date written over an ISO date",
                )
