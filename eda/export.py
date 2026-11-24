"""eda.export — Phase 3 table export: every list-of-dicts in the summary
becomes a CSV under the tables directory, so the report cites only
code-generated numbers (zero hand-typed values).

Naming: <SECTION>_<KEY>__<SUBKEY>.csv, deterministic order, union of dict
keys as columns (first-seen order).  Nested lists inside a cell are
JSON-encoded so nothing is silently dropped.
"""

import csv
import json
import os


def _is_tabular(x):
    return (isinstance(x, list) and len(x) >= 1
            and all(isinstance(row, dict) for row in x))


def export_tables(summary, out_dir, meta_keys=("meta",)):
    if not out_dir:
        return "tables export skipped (no --tables dir given)"
    os.makedirs(out_dir, exist_ok=True)
    written = []

    def scalarize(v):
        if isinstance(v, (list, dict)):
            return json.dumps(v, separators=(",", ":"), allow_nan=False)
        return v

    def emit(prefix, rows):
        cols, seen = [], set()
        for row in rows:
            for k in row:
                if k not in seen:
                    seen.add(k)
                    cols.append(k)
        name = "__".join(prefix) + ".csv"
        path = os.path.join(out_dir, name)
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for row in rows:
                w.writerow([scalarize(row.get(c)) for c in cols])
        written.append(name)

    def walk(node, prefix):
        if isinstance(node, dict):
            for k in sorted(node):
                v = node[k]
                p2 = prefix + [str(k)]
                if k in meta_keys:
                    continue
                if _is_tabular(v):
                    emit(p2, v)
                elif isinstance(v, (dict, list)):
                    walk(v, p2)
        elif isinstance(node, list):
            for i, item in enumerate(node):
                if isinstance(item, (dict, list)):
                    walk(item, prefix + [str(i)])

    walk(summary, [])
    return "wrote %d CSV tables to %s" % (len(written), out_dir)
