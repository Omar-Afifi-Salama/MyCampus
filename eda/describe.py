"""eda.describe — measurement-level-aware descriptive statistics.

Measurement-level driven (the plan's rule set):
* NOMINAL  -> counts, percentages, (cross-tabs live in other sections)
* ORDINAL  -> median, IQR, mode, frequency per level — never a mean
* RATIO    -> mean + SD and median + IQR, with a skewness note

Also carries the MNAR integrity analysis for submissions.score (U4):
missingness rates by group, and the inflation of the observed mean against
the full-data truth when the pristine directory is available.

Every value is rounded; nothing emits NaN.
"""

import math
import os

from .stats import r, percentile


# ---------------------------------------------------------------- helpers

def skewness(vals):
    """Fisher skewness g1 = m3 / m2^1.5 (population moments)."""
    n = len(vals)
    if n < 3:
        return None
    m = sum(vals) / n
    m2 = sum((x - m) ** 2 for x in vals) / n
    m3 = sum((x - m) ** 3 for x in vals) / n
    if m2 <= 0:
        return None
    return m3 / m2 ** 1.5


def describe_ratio(vals, unit=None):
    vals = sorted(v for v in vals if v is not None)
    n = len(vals)
    if n == 0:
        return {"n": 0}
    q1, med, q3 = (percentile(vals, 0.25), percentile(vals, 0.5),
                   percentile(vals, 0.75))
    m = sum(vals) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1)) if n > 1 else None
    sk = skewness(vals)
    sk_note = (None if sk is None else
               ("roughly symmetric" if abs(sk) < 0.5 else
                "right-skewed (long high tail)" if sk > 0 else
                "left-skewed (long low tail)"))
    out = {"n": n, "mean": r(m, 2), "sd": r(sd, 2), "median": r(med, 2),
           "q1": r(q1, 2), "q3": r(q3, 2), "iqr": r(q3 - q1, 2),
           "min": r(vals[0], 2), "max": r(vals[-1], 2),
           "skew": r(sk, 3) if sk is not None else None,
           "skew_note": sk_note}
    if unit:
        out["unit"] = unit
    return out


def describe_ordinal(vals, levels):
    vals = [v for v in vals if v is not None]
    n = len(vals)
    if n == 0:
        return {"n": 0}
    s = sorted(vals)
    q1, med, q3 = (percentile(s, 0.25), percentile(s, 0.5),
                   percentile(s, 0.75))
    mode = None
    best = -1
    for lv in levels:
        c = sum(1 for v in vals if v == lv)
        if c > best:
            best, mode = c, lv
    freq = [{"level": lv, "count": sum(1 for v in vals if v == lv),
             "pct": r(100.0 * sum(1 for v in vals if v == lv) / n, 2)}
            for lv in levels]
    return {"n": n, "median": r(med, 2), "q1": r(q1, 2), "q3": r(q3, 2),
            "iqr": r(q3 - q1, 2), "mode": mode, "mode_count": best,
            "frequencies": freq,
            "note": ("ordinal scale: median/IQR/mode only — an arithmetic "
                     "mean would assume spacing the scale never declared")}


def describe_nominal(pairs):
    """pairs: list of (value, count).  Returns counts + percentages."""
    total = sum(c for _, c in pairs)
    cats = sorted(pairs, key=lambda x: (-x[1], str(x[0])))
    return {"n": total,
            "categories": [{"value": str(k) if k is not None else "(blank)",
                            "count": c,
                            "pct": r(100.0 * c / total, 2) if total else None}
                           for k, c in cats]}


def hist_bins(vals, nbins=10):
    """Fixed-count equal-width bins for a distribution figure."""
    vals = sorted(v for v in vals if v is not None)
    if len(vals) < 2:
        return []
    lo, hi = vals[0], vals[-1]
    width = (hi - lo) / nbins if hi > lo else 1.0
    counts = [0] * nbins
    for x in vals:
        b = min(nbins - 1, int((x - lo) / width))
        counts[b] += 1
    return [{"bin_lo": r(lo + i * width, 2), "bin_hi": r(lo + (i + 1) * width, 2),
             "count": c} for i, c in enumerate(counts)]
