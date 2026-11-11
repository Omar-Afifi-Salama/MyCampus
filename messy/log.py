"""The injections log (the grading key) and the output invariant checks.

Every planted change lands in the `problems` list held in messy/state.py
(via add_entry/plant). This module turns that list into
injections_log.json -- with the reconciliation asserts that refuse to ship
a log whose per-block counts disagree with its entries -- and verifies the
invariants the plan demands of the messy/ directory.
"""

from __future__ import annotations

import json
import os

from . import state
from .state import (
    BLOCK_NAMES,
    FROZEN_HEADERS,
    GENERATED_AT,
    SEED,
    count_csv_rows,
    fingerprint_csv_files,
)


def write_log(log_path, clean_dir, messy_dir):
    """Build, reconcile and dump the log document."""
    log_document = {
        "seed": SEED,
        "generated_at": GENERATED_AT,
        "scale": state.active_scale,
        "clean_source": clean_dir,
        "messy_output": messy_dir,
        "problems": state.problems,
        "summary": {
            "by_block": {
                str(b): {"name": BLOCK_NAMES[b], "count": state.by_block.get(b, 0)}
                for b in sorted(BLOCK_NAMES)
            },
            "by_track": dict(sorted(state.by_track.items())),
            "total": len(state.problems),
        },
    }
    assert len(state.problems) == sum(state.by_block.values()) == log_document["summary"]["total"], (
        "log reconciliation failed: entries vs per-block counts"
    )
    for entry in state.problems:
        for field in ("block", "name", "table", "key", "column", "original", "planted", "_note"):
            assert field in entry, f"log entry missing field {field!r}"
    with open(log_path, "w", encoding="utf-8") as handle:
        json.dump(log_document, handle, indent=1)


def verify_outputs(in_dir, out_dir, clean_before, inserted):
    """Assert the invariants the plan demands."""
    messy_dir = os.path.join(out_dir, "messy")
    clean_dir = os.path.join(in_dir, "clean")

    # (a) clean never modified (md5 + size + mtime)
    clean_after = fingerprint_csv_files(clean_dir)
    for path, meta in clean_before.items():
        assert path in clean_after, f"clean file vanished: {path}"
        after = clean_after[path]
        assert after["md5"] == meta["md5"] and after["size"] == meta["size"], (
            f"clean file modified by make_messy: {path}"
        )

    # (b) messy headers byte-identical to the frozen ones, for EVERY file
    for name in sorted(os.listdir(messy_dir)):
        table = name[:-4]
        if table not in FROZEN_HEADERS:
            continue
        with open(os.path.join(messy_dir, name), "r", encoding="utf-8") as handle:
            first_line = handle.readline().rstrip("\r\n")
        assert first_line == FROZEN_HEADERS[table], (
            f"frozen header byte-mismatch in messy/{name}"
        )

    # (c) row counts: messy = clean + exactly the inserted duplicates
    for name in sorted(os.listdir(messy_dir)):
        table = name[:-4]
        if table not in FROZEN_HEADERS or not os.path.exists(os.path.join(clean_dir, name)):
            continue
        clean_rows = count_csv_rows(os.path.join(clean_dir, name))
        messy_rows = count_csv_rows(os.path.join(messy_dir, name))
        expected = clean_rows + inserted.get(table, 0)
        assert messy_rows >= clean_rows, f"row count shrank in {table}"
        assert messy_rows == expected, (
            f"row count invariant broken in {table}: messy={messy_rows}, "
            f"expected clean={clean_rows} + inserted={inserted.get(table, 0)}"
        )
