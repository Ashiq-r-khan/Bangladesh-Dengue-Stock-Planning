"""Short supply is shared in proportion to need, plan decisions 10 and 31."""


def allocate(need, cap):
    """Each division gets cap x need / total need when total need is above the cap, otherwise its need."""
    total = need.sum()
    return need if total <= cap else need * (cap / total)
