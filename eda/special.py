"""eda.special — p-value special functions, pure Python (no scipy).

Chi-square / gamma upper tail via the regularized incomplete gamma
(series when x < a+1, Lentz continued fraction otherwise); t and F via the
regularized incomplete beta; normal two-sided tail via math.erfc.
Tolerances ~1e-14; the self-test in eda.tests reproduces 7/7 reference
values to 4 decimals.
"""

import math

_EPS = 3.0e-14
_MAXIT = 300


def _lgamma(x):
    return math.lgamma(x)


def _gser(a, x):
    """Series for P(a,x); returns (P, Q).  Used when x < a + 1."""
    ap, s, d = a, 1.0 / a, 1.0 / a
    for _ in range(_MAXIT):
        ap += 1.0
        d *= x / ap
        s += d
        if abs(d) < abs(s) * _EPS:
            break
    p = s * math.exp(-x + a * math.log(x) - _lgamma(a))
    return p, 1.0 - p


def _gcf(a, x):
    """Continued fraction for Q(a,x) (Lentz).  Used when x >= a + 1."""
    tiny = 1.0e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, _MAXIT + 1):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < _EPS:
            break
    q = math.exp(-x + a * math.log(x) - _lgamma(a)) * h
    return q


def _lgamma(x):
    return math.lgamma(x)


def gammainc_upper(a, x):
    """Regularized upper incomplete gamma Q(a, x) = Gamma(a,x)/Gamma(a)."""
    if x < 0 or a <= 0:
        return None
    if x == 0:
        return 1.0
    if x < a + 1.0:
        return _gser(a, x)[1]
    return _gcf(a, x)


def chi2_sf(x, df):
    """Upper-tail probability of the chi-square distribution."""
    if x is None or df is None or df <= 0:
        return None
    if x <= 0:
        return 1.0
    return gammainc_upper(df / 2.0, x / 2.0)


def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny_guard(d):
        d = tiny_guard(d)
    d = 1.0 / d
    h = d
    for m in range(1, _MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny_guard(d):
            d = tiny_guard(d)
        c = 1.0 + aa / c
        if abs(c) < tiny_guard(c):
            c = tiny_guard(c)
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny_guard(d):
            d = tiny_guard(d)
        c = 1.0 + aa / c
        if abs(c) < tiny_guard(c):
            c = tiny_guard(c)
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < _EPS:
            break
    return h


def tiny_guard(v):
    return 1.0e-300 if abs(v) < 1.0e-300 else v


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x is None or a <= 0 or b <= 0:
        return None
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = _lgamma(a + b) - _lgamma(a) - _lgamma(b)
    front = math.exp(lb + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_sf_two(x, df):
    """Two-sided p-value for Student t with df degrees of freedom."""
    if x is None or df is None or df <= 0:
        return None
    if not math.isfinite(x):
        return 0.0
    return betainc(df / 2.0, 0.5, df / (df + x * x))


def f_sf(x, df1, df2):
    """Upper-tail probability of the F distribution."""
    if x is None or df1 is None or df2 is None or df1 <= 0 or df2 <= 0:
        return None
    if x <= 0:
        return 1.0
    return betainc(df2 / 2.0, df1 / 2.0, df2 / (df2 + df1 * x))


def norm_sf_two(z):
    """Two-sided p-value for a standard normal statistic."""
    if z is None or not math.isfinite(z):
        return None
    return math.erfc(abs(z) / math.sqrt(2.0))


