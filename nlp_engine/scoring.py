def coverage(pairs):
    """Weighted concept coverage K = sum(w*s) / sum(w) * 100.

    pairs: iterable of (weight, score) with score between 0 and 1.
    This is a transparent coverage indicator, not a validated measure of mastery.
    """
    pairs = list(pairs)
    total = sum(w for w, _ in pairs)
    if total <= 0:
        return 0.0
    return round(sum(w * s for w, s in pairs) / total * 100, 1)


def priority(score_percent):
    """Initial product rules from the project guide; calibrate with real feedback."""
    if score_percent < 50:
        return "high"
    if score_percent < 75:
        return "medium"
    return "low"
