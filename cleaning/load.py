# -*- coding: utf-8 -*-
"""cleaning.load — S0: raw view registration (verbatim from clean_data.py)."""

from __future__ import annotations

import os

from .common import Ctx, HEADERS, NULLSTR, TABLES, sqlq, sqlq_col


# ================================================================== S0 load
def stage_S0(ctx: Ctx):
    """Register the 12 input CSVs as ALL-VARCHAR DuckDB views and assert the
    frozen header contract on the way in (fail loudly on a wrong file)."""
    print("S0 · loading raw views (ALL-VARCHAR, empty-cell sentinel kept)")
    for t in TABLES:
        path = os.path.join(ctx.args.in_, t + ".csv")
        if not os.path.exists(path):
            cols = ", ".join(f"CAST(NULL AS VARCHAR) AS {sqlq_col(c)}" for c in HEADERS[t])
            ctx.conn.execute(f'CREATE OR REPLACE VIEW "raw_{t}" AS '
                             f'SELECT {cols} WHERE FALSE')
            ctx.missing.add(t)
            ctx.report_note.append(f"{t}.csv missing in input dir — treated as empty")
            ctx.views[t] = f"raw_{t}"
            ctx.count_in[t] = 0
            continue
        ctx.conn.execute(
            f'CREATE OR REPLACE VIEW "raw_{t}" AS SELECT * FROM read_csv('
            f'{sqlq(path)}, header=true, all_varchar=true, nullstr={sqlq(NULLSTR)})')
        got = [r[0] for r in ctx.conn.execute(
            f'SELECT column_name FROM (DESCRIBE "raw_{t}")').fetchall()]
        if got != HEADERS[t]:
            raise SystemExit(
                f"FROZEN HEADER VIOLATION (read): {t}.csv columns {got} != {HEADERS[t]}")
        ctx.views[t] = f"raw_{t}"
        ctx.count_in[t] = ctx.q1(f'SELECT count(*) FROM "raw_{t}"', 0)
    ctx.log("S0", "registered raw synchronous ALL-VARCHAR views",
            len(TABLES) - len(ctx.missing),
            "empty cells stay as '' thanks to the sentinel, so S2 can count them")
    return ctx
