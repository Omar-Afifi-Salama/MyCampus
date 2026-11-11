# =====================================================================
# SECTION 2 - tiny RNG helpers. Every random decision in this script calls
# one of these, so the WHOLE world comes out of ONE stream (random.Random
# seeded from gen.config.SEED, e.g. "MyCampus" -- a str seed is hashed with
# SHA-512, version=2, so it is deterministic across runs)
# in a fixed order: same scale -> byte-identical outputs.
# =====================================================================

import math
import random

from gen.config import SEED

RNG = random.Random(SEED)   # re-seeded at the top of main() too


def clip(x, lo, hi):
    """Keep x inside [lo, hi]; used wherever a law is clipped."""
    return lo if x < lo else (hi if x > hi else x)


def rf():
    """One uniform draw, U(0,1)."""
    return RNG.random()


def rgauss(mu, sd):
    """One normal draw."""
    return RNG.gauss(mu, sd)


def rint(a, b):
    """One integer draw, a..b inclusive."""
    return RNG.randint(a, b)


def rpick(seq):
    """One uniform choice from a non-empty sequence."""
    return seq[RNG.randrange(len(seq))]


def roll_weighted(items, weights):
    """One choice from items with weights (inverse-CDF on the fly)."""
    x = rf() * sum(weights)
    acc = 0.0
    for it, w in zip(items, weights):
        acc += w
        if x <= acc:
            return it
    return items[-1]


def roll_weighted_sample(items, weights, k):
    """k DISTINCT items, weighted (pop-out sampling). Used for module choice
    (program-affine + random) and for picking the wellbeing opt-in cohort."""
    pool = list(range(len(items)))
    wts = list(weights)
    out = []
    for _ in range(min(k, len(pool))):
        i = 0
        x = rf() * sum(wts)
        acc = 0.0
        for j, w in enumerate(wts):
            acc += w
            if x <= acc:
                i = j
                break
        out.append(items[pool[i]])
        pool.pop(i)
        wts.pop(i)
    return out


def rpoisson(lam):
    """A Poisson-like COUNT draw using the single stream: exact Knuth loop
    for small lam (weekends), normal approximation when lam is large
    (fast weekday clicks). 'poisson_like' in one helper."""
    if lam <= 0:
        return 0
    if lam < 15.0:
        L = math.exp(-lam)
        k, p = 0, 1.0
        while p > L:
            k += 1
            p *= rf()
        return k - 1
    return max(0, int(round(RNG.gauss(lam, math.sqrt(lam)))))
