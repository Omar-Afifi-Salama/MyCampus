"""Grade formulas from Phase 2 report, section 6 (pure Python, no pandas)."""

def standing(items):
    """items: iterable of (score, max_score, weight_pct); ungraded items (score None/NaN) are skipped.
    Returns (weighted_earned, weight_graded, standing_pct or None). Ungraded work is never counted as 0."""
    earned = graded = 0.0
    for score, max_score, weight in items:
        if score is None or score != score or not max_score:
            continue
        earned += score / max_score * weight
        graded += weight
    return earned, graded, (earned / graded * 100 if graded else None)

def needed_on_rest(earned, graded, target, total=100):
    """Average % needed on the remaining weight to finish with `target`%. None if nothing remains."""
    rest = total - graded
    return None if rest <= 0 else (target - earned) / rest * 100
