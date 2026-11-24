"""eda.tests — hypothesis tests with p-values and effect sizes, pure Python.

No scipy in this project: the p-value machinery lives in eda.special and is
auditable line by line (chi-square, t, F, normal tails).

Tests (each returns None-valued fields, never NaN, when a group is too small):
chi2_test       Pearson chi-square on a contingency table (+ Cramér's V)
mannwhitney     Mann-Whitney U, normal approximation with tie correction
                (+ rank-biserial correlation)
kruskal         Kruskal-Wallis H, tie corrected (+ eta²_H)
welch_t         Welch's unequal-variance t (+ Cohen's d on the pooled sd)
anova_oneway    one-way ANOVA F (+ eta²)
spearman        Spearman rho via average ranks + t approximation p-value
pearson_p       Pearson r with a t-approximation p-value
odds_ratio_2x2  odds ratio with a Wald CI for a 2x2 table
"""

import math

from .special import chi2_sf, t_sf_two, f_sf, norm_sf_two, gammainc_upper
from .stats import pearson

# ---------------------------------------------------------- helpers


def mean(v):
    return sum(v) / len(v) if v else None


def var(v):
    n = len(v)
    if n < 2:
        return None
    m = mean(v)
    return sum((x - m) ** 2 for x in v) / (n - 1)


def median(v):
    s = sorted(v)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def rankdata(vals):
    """Average ranks (1-based), ties share the mean rank.  Stable sort."""
    order = sorted(range(len(vals)), key=lambda i: (vals[i], i))
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def tied_groups(vals):
    """Count of tied values at each tie level t (t >= 2), for corrections."""
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    return [c for c in counts.values() if c >= 2]


# ---------------------------------------------------------- the tests

def chi2_test(rows):
    """Pearson chi-square on an r x c contingency table (list of lists).

    Returns chi2, df, p, cramers_v, n.  Zero rows/cols with no observed
    marginal are dropped first (they carry no information).
    """
    rows = [r for r in rows if sum(r) > 0]
    rows = [r for r in rows]
    if not rows:
        return None
    ncols = max(len(r) for r in rows)
    rows = [list(r) + [0] * (ncols - len(r)) for r in rows]
    col_sums = [sum(r[j] for r in rows) for j in range(ncols)]
    keep = [j for j in range(ncols) if col_sums[j] > 0]
    rows = [[r[j] for j in keep] for r in rows]
    col_sums = [col_sums[j] for j in keep]
    r_n, c_n = len(rows), len(keep)
    if r_n < 2 or c_n < 2:
        return None
    n = sum(col_sums)
    row_sums = [sum(r) for r in rows]
    chi2 = 0.0
    for i in range(r_n):
        for j in range(c_n):
            exp = row_sums[i] * col_sums[j] / n
            if exp > 0:
                d = rows[i][j] - exp
                chi2 += d * d / exp
    df = (r_n - 1) * (c_n - 1)
    k = min(r_n, c_n)
    return {
        "test": "chi-square", "chi2": round(chi2, 3), "df": df,
        "p": round(chi2_sf(chi2, df), 4), "n": n,
        "cramers_v": round(math.sqrt(chi2 / (n * (k - 1))), 3),
        "note": ("Cramér's V: 0 = no association, 1 = perfect; "
                 "<0.1 negligible, ~0.3 moderate, >0.5 strong"),
    }


def mannwhitney(a, b):
    """Mann-Whitney U with tie-corrected normal approximation."""
    a = [v for v in a if v is not None]
    b = [v for v in b if v is not None]
    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2:
        return None
    allv = a + b
    ranks = rankdata(allv)
    r1 = sum(ranks[:n1])
    u1 = r1 - n1 * (n1 + 1) / 2.0
    u2 = n1 * n2 - u1
    u = min(u1, u2)
    n = n1 + n2
    ties = tied_groups(allv)
    sigma2 = n1 * n2 / 12.0 * ((n + 1) - sum(t ** 3 - t for t in ties)
                               / (n * (n - 1)))
    mu = n1 * n2 / 2.0
    z = (u - mu + 0.5) / math.sqrt(sigma2) if sigma2 > 0 else 0.0
    return {
        "test": "mann-whitney U", "u1": round(u1, 1), "u": round(u, 1),
        "n_a": n1, "n_b": n2,
        "p": round(norm_sf_two(z), 4),
        "median_a": round(median(a), 3), "median_b": round(median(b), 3),
        "rank_biserial": round(1.0 - 2.0 * u / (n1 * n2), 3),
        "note": ("non-parametric: no distribution assumption; "
                 "rank-biserial is the effect size (0 = no shift)"),
    }


def kruskal(groups, labels=None):
    """Kruskal-Wallis H (tie corrected) with eta²_H effect size."""
    groups = [[v for v in g if v is not None] for g in groups]
    groups = [g for g in groups if len(g) >= 2]
    k = len(groups)
    if k < 2:
        return None
    labels = labels or [str(i + 1) for i in range(len(groups))]
    labels = [labels[i] for i, g in enumerate(groups)
              if len(g) >= 2] if labels else labels
    allv = [v for g in groups for v in g]
    n = len(allv)
    ranks = rankdata(allv)
    pos, i = 0, 0
    h_num = 0.0
    sizes = []
    names = []
    for gi, g in enumerate(groups):
        rsum = sum(ranks[pos:pos + len(g)])
        h_num += rsum * rsum / len(g)
        sizes.append(len(g))
        names.append(labels[gi] if gi < len(labels) else str(gi + 1))
        pos += len(g)
    h = 12.0 / (n * (n + 1)) * h_num - 3.0 * (n + 1)
    ties = tied_groups(allv)
    if ties:
        c = 1.0 - sum(t ** 3 - t for t in ties) / (n ** 3 - n)
        if c > 0:
            h /= c
    df = k - 1
    eta2 = (h - k + 1) / (n - k) if n > k else None
    return {
        "test": "kruskal-wallis H", "h": round(h, 3), "df": df,
        "p": round(chi2_sf(h, df), 4), "n": n, "k": k,
        "group_sizes": dict(zip(names, sizes)),
        "eta2_h": round(eta2, 3) if eta2 is not None else None,
        "note": ("non-parametric one-way test; eta2_H: fraction of rank "
                 "variance explained by group membership"),
    }


def welch_t(a, b):
    """Welch's t (unequal variances) + Cohen's d on the pooled sd."""
    a = [v for v in a if v is not None]
    b = [v for v in b if v is not None]
    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2:
        return None
    m1, m2 = mean(a), mean(b)
    v1, v2 = var(a), var(b)
    if v1 is None or v2 is None:
        return None
    se2 = v1 / n1 + v2 / n2
    if se2 <= 0:
        return None
    t = (m1 - m2) / math.sqrt(se2)
    df = se2 * se2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
    sp = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    return {
        "test": "welch t", "t": round(t, 3), "df": round(df, 1),
        "p": round(t_sf_two(abs(t), df), 4),
        "n_a": n1, "n_b": n2,
        "mean_a": round(m1, 3), "mean_b": round(m2, 3),
        "cohens_d": round((m1 - m2) / sp, 3) if sp > 0 else None,
        "note": ("unequal-variance t-test; Cohen's d: 0.2 small, "
                 "0.5 medium, 0.8 large"),
    }


def anova_oneway(groups, labels=None):
    """One-way ANOVA F + eta².  Assumption-gated by the caller."""
    groups = [[v for v in g if v is not None] for g in groups]
    groups = [g for g in groups if len(g) >= 2]
    k = len(groups)
    if k < 2:
        return None
    allv = [v for g in groups for v in g]
    n = len(allv)
    gm = mean(allv)
    ssb = sum(len(g) * (mean(g) - gm) ** 2 for g in groups)
    ssw = sum((v - mean(g)) ** 2 for g in groups for v in g)
    df1, df2 = k - 1, n - k
    if df2 <= 0 or ssw <= 0:
        return None
    f = (ssb / df1) / (ssw / df2)
    labels = labels or [str(i + 1) for i in range(len(groups))]
    return {
        "test": "anova F", "f": round(f, 3), "df1": df1, "df2": df2,
        "p": round(f_sf(f, df1, df2), 4), "n": n, "k": k,
        "eta2": round(ssb / (ssb + ssw), 3),
        "group_means": {labels[i]: round(mean(g), 2)
                        for i, g in enumerate(groups)},
        "note": ("parametric: assumes roughly equal, normal-ish group "
                 "variances — used only where the caller checked this"),
    }


def _rank_corr_p(rho, n):
    if rho is None or n < 3 or abs(rho) >= 1.0:
        return None
    t = rho * math.sqrt((n - 2) / (1.0 - rho * rho))
    return t_sf_two(abs(t), n - 2)


def spearman(xs, ys):
    """Spearman rho via average ranks + t-approximation p-value."""
    pairs = [(x, y) for x, y in zip(xs, ys)
             if x is not None and y is not None]
    n = len(pairs)
    if n < 3:
        return None
    rx = rankdata([p[0] for p in pairs])
    ry = rankdata([p[1] for p in pairs])
    rho = pearson(rx, ry)
    return {
        "test": "spearman rho", "rho": round(rho, 3) if rho is not None else None,
        "p": (round(_rank_corr_p(rho, n), 4)
              if rho not in (None, 0.0) else (0.0 if rho == 0.0 else None)),
        "n": n,
        "note": "monotone association on ranks; robust to skew and ties",
    }


def pearson_with_p(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys)
             if x is not None and y is not None]
    n = len(pairs)
    if n < 3:
        return None
    r = pearson([p[0] for p in pairs], [p[1] for p in pairs])
    return {
        "test": "pearson r", "r": round(r, 3) if r is not None else None,
        "p": round(_rank_corr_p(r, n), 4) if r is not None else None, "n": n,
        "note": "linear association; check skew before trusting",
    }


def odds_ratio_2x2(rows):
    """Odds ratio + 95% Wald CI for a 2x2 table [[a,b],[c,d]]."""
    a, b, c, d = (float(x) for x in (rows[0][0], rows[0][1],
                                     rows[1][0], rows[1][1]))
    if a * d == 0 and b * c == 0:
        return None
    or_ = (a * d) / (b * c) if b * c > 0 else float("inf")
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d) if 0 not in (a, b, c, d) \
        else None
    if se is None:
        return {"odds_ratio": round(or_, 3) if or_ != float("inf") else None,
                "ci95": None, "note": "zero cell — CI unreliable"}
    lo, hi = math.exp(math.log(or_) - 1.96 * se), math.exp(math.log(or_) + 1.96 * se)
    return {"odds_ratio": round(or_, 3),
            "ci95": [round(lo, 3), round(hi, 3)],
            "note": "OR > 1: the 'exposed' row carries higher odds of the first column"}


def selftest():
    """Spot-check the p-value machinery against known reference values."""
    checks = [
        ("chi2_sf(3.8415, 1) ~ 0.05", abs(chi2_sf(3.841458820694124, 1) - 0.05) < 1e-4),
        ("chi2_sf(5.9915, 2) ~ 0.05", abs(chi2_sf(5.991464547107979, 2) - 0.05) < 1e-4),
        ("chi2_sf(18.307, 10) ~ 0.05", abs(chi2_sf(18.307038053275146, 10) - 0.05) < 1e-4),
        ("t_sf_two(2.0423, 30) ~ 0.05", abs(t_sf_two(2.042272456301215, 30) - 0.05) < 1e-4),
        ("t_sf_two(1.96, big) ~ 0.05", abs(t_sf_two(1.959963984540054, 1e6) - 0.05) < 1e-4),
        ("f_sf(3.478, 4, 10) ~ 0.05", abs(f_sf(3.4780497, 4, 10) - 0.05) < 1e-4),
        ("gammainc_upper(0.5, 1) = erfc(1)", abs(gammainc_upper(0.5, 1.0) - math.erfc(1.0)) < 1e-6),
    ]
    bad = [name for name, ok in checks if not ok]
    return (True, "%d/%d reference checks passed" % (len(checks) - len(bad),
                                                     len(checks))) if not bad \
        else (False, "FAILED: " + ", ".join(bad))

def selftest():
    """Spot-check the p-value machinery against known reference values."""
    checks = [
        ("chi2_sf(3.8415, 1) ~ 0.05", abs(chi2_sf(3.841458820694124, 1) - 0.05) < 1e-4),
        ("chi2_sf(5.9915, 2) ~ 0.05", abs(chi2_sf(5.991464547107979, 2) - 0.05) < 1e-4),
        ("chi2_sf(18.307, 10) ~ 0.05", abs(chi2_sf(18.307038053275146, 10) - 0.05) < 1e-4),
        ("t_sf_two(2.0423, 30) ~ 0.05", abs(t_sf_two(2.042272456301215, 30) - 0.05) < 1e-4),
        ("t_sf_two(1.96, big) ~ 0.05", abs(t_sf_two(1.959963984540054, 1e6) - 0.05) < 1e-4),
        ("f_sf(3.478, 4, 10) ~ 0.05", abs(f_sf(3.4780497, 4, 10) - 0.05) < 1e-4),
        ("gammainc_upper(0.5, 1) = erfc(1)", abs(gammainc_upper(0.5, 1.0) - math.erfc(1.0)) < 1e-6),
    ]
    bad = [name for name, ok in checks if not ok]
    return (True, "%d/%d reference checks passed" % (len(checks) - len(bad),
                                                     len(checks))) if not bad \
        else (False, "FAILED: " + ", ".join(bad))
