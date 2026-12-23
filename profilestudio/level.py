"""Overall level of a profile, from 1 to 10, computed from public activity only."""
import math

# signal: (weight, amount that earns the whole weight). The weights add up to 100.
LEVEL_SIGNALS = {
    "merged_prs": (30, 1000),
    "reviews": (20, 1000),
    "issues": (10, 500),
    "answers": (10, 100),
    "stars": (15, 5000),
    "repos": (15, 100),
}


def level_of(amounts):
    """amounts: {key of LEVEL_SIGNALS: number}. Logarithmic, so the first contributions count the most."""
    score = sum(weight * min(1, math.log1p(amounts[key]) / math.log1p(full))
                for key, (weight, full) in LEVEL_SIGNALS.items())
    return min(10, 1 + int(score / 10))
