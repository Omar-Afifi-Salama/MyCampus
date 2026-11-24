"""eda.stats — the pure-python statistics toolkit (deterministic, no numpy).

Contents: JSON rounding, Pearson r, interpolated percentiles, tercile
cutpoints, Gaussian elimination (partial pivoting), OLS via normal equations,
logistic regression via IRLS/Newton, Mann-Whitney AUC, Brier score.
"""

import math


def r(x, nd=4):
    """Round for JSON.  Never emits NaN: non-finite floats -> None (null)."""
    if x is None:
        return None
    if isinstance(x, bool):
        return x
    if isinstance(x, int):
        return x
    x = float(x)
    if not math.isfinite(x):
        return None
    return round(x, nd)


def pearson(xs, ys):
    n = len(xs)
    if n < 2 or n != len(ys):
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0.0 or syy <= 0.0:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy)


def percentile(sorted_vals, p):
    """Linear-interpolated percentile on an ascending list (deterministic)."""
    n = len(sorted_vals)
    if n == 0:
        return None
    if n == 1:
        return float(sorted_vals[0])
    pos = (n - 1) * p
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def tercile_cutpoints(values):
    s = sorted(v for v in values if v is not None)
    return percentile(s, 1.0 / 3.0), percentile(s, 2.0 / 3.0)


def tercile_of(v, cuts):
    if v is None or cuts[0] is None:
        return None
    if v <= cuts[0]:
        return 1
    if v <= cuts[1]:
        return 2
    return 3


def solve(aug, m):
    """Gaussian elimination with partial pivoting on an m x (m+1) system."""
    for col in range(m):
        piv_row, piv = col, abs(aug[col][col])
        for rr in range(col + 1, m):
            v = abs(aug[rr][col])
            if v > piv:
                piv, piv_row = v, rr
        if piv < 1e-11:
            aug[piv_row][col] = 1e-9  # degenerate column: tiny fixed boost
        if piv_row != col:
            aug[col], aug[piv_row] = aug[piv_row], aug[col]
        pv = aug[col][col]
        for k in range(col, m + 1):
            aug[col][k] /= pv
        for rr in range(m):
            if rr != col:
                f = aug[rr][col]
                if f != 0.0:
                    row_r, row_c = aug[rr], aug[col]
                    for k in range(col, m + 1):
                        row_r[k] -= f * row_c[k]
    return [aug[i][m] for i in range(m)]


def ols_fit(cols, y):
    """cols: list of feature columns; y: target list.
    Returns (coefs aligned to cols, resid_sd on train)."""
    n, m = len(y), len(cols)
    used = [j for j in range(m) if (max(cols[j]) - min(cols[j])) > 1e-12]
    k = len(used)
    aug = [[0.0] * (k + 1) for _ in range(k)]
    for a in range(k):
        ca = cols[used[a]]
        for b in range(a, k):
            s = sum(x * z for x, z in zip(ca, cols[used[b]]))
            if a == b:
                s += 1e-9  # pure numerical safety
            aug[a][b] = s
            aug[b][a] = s
        aug[a][k] = sum(x * z for x, z in zip(ca, y))
    coef = solve(aug, k)
    full = [0.0] * m
    for a in range(k):
        full[used[a]] = coef[a]
    ssr = 0.0
    for i, yv in enumerate(y):
        pred = sum(c * cols[j][i] for j, c in enumerate(full) if c != 0.0)
        d = yv - pred
        ssr += d * d
    return full, math.sqrt(ssr / max(n - k, 1))


def irls_logit(cols, y, iters=8, ridge=1e-6):
    """Logistic regression by IRLS/Newton.  cols[0] is the ones column.
    Ridge on non-intercept coefficients only; ~8 iterations, deterministic."""
    n, m = len(y), len(cols)
    beta = [0.0] * m
    for _ in range(iters):
        p = []
        for i in range(n):
            eta = beta[0] + sum(beta[j] * cols[j][i] for j in range(1, m))
            p.append(1.0 / (1.0 + math.exp(-min(max(eta, -30.0), 30.0))))
        w = [max(pi * (1.0 - pi), 1e-9) for pi in p]
        resid = [y[i] - p[i] for i in range(n)]
        grad = [sum(resid)]
        for j in range(1, m):
            cj = cols[j]
            grad.append(sum(rr * cj[i] for i, rr in enumerate(resid)) - ridge * beta[j])
        H = [[0.0] * m for _ in range(m)]
        wa = [0.0] * n
        for a in range(m):
            ca = cols[a]
            if a > 0:
                for i in range(n):
                    wa[i] = w[i] * ca[i]
            for b in range(a, m):
                cb = cols[b]
                s = sum(w) if a == 0 else sum(wa[i] * cb[i] for i in range(n))
                if a == b and a > 0:
                    s += ridge
                H[a][b] = s
                H[b][a] = s
        step = solve([row[:] + [grad[i]] for i, row in enumerate(H)], m)
        beta = [beta[i] + step[i] for i in range(m)]
    return beta


def predict_logit(beta, cols):
    out = []
    for i in range(len(cols[0])):
        eta = beta[0] + sum(beta[j] * cols[j][i] for j in range(1, len(beta)))
        eta = min(max(eta, -30.0), 30.0)
        out.append(1.0 / (1.0 + math.exp(-eta)))
    return out


def auc_ours(y, s):
    """Mann-Whitney AUC; ties get average ranks (stable sort -> deterministic)."""
    pairs = sorted(zip(s, y))
    n1 = sum(y)
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    i, sum_pos = 0, 0.0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        n_pos = sum(1 for k in range(i, j + 1) if pairs[k][1] == 1)
        sum_pos += avg_rank * n_pos  # every tied row shares the average rank
        i = j + 1
    return (sum_pos - n1 * (n1 + 1) / 2.0) / (n0 * n1)


def brier_ours(y, p):
    return sum((pi - yi) ** 2 for pi, yi in zip(p, y)) / len(y)
