"""Reorder point for a target fill rate, with and without a waiting time that customers accept.

The stock is checked all the time. When it falls to the reorder point, a fixed quantity is ordered.
Fill rate = share of demand met on time. Demand is normal, and its variance grows with time.
If customers accept a wait of g weeks, the stock only has to protect lead time - g weeks.
"""
from math import sqrt
from random import Random
from statistics import NormalDist

NORMAL = NormalDist()


def fill_rate(reorder_point, quantity, weekly_mean, weekly_sd, weeks):
    """1 - expected shortage per order cycle / order quantity."""
    mean, sd = weekly_mean * weeks, weekly_sd * sqrt(weeks)
    z = (reorder_point - mean) / sd
    shortage = sd * (NORMAL.pdf(z) - z * (1 - NORMAL.cdf(z)))
    return 1 - shortage / quantity


def reorder_point(target, quantity, weekly_mean, weekly_sd, weeks):
    """Smallest reorder point that reaches the target (fill rate rises with it, so bisect)."""
    mean, sd = weekly_mean * weeks, weekly_sd * sqrt(weeks)
    low, high = mean - 10 * sd - quantity, mean + 10 * sd
    for _ in range(100):
        middle = (low + high) / 2
        if fill_rate(middle, quantity, weekly_mean, weekly_sd, weeks) < target:
            low = middle
        else:
            high = middle
    return high


def simulate_fill_rate(reorder_point, quantity, weekly_mean, weekly_sd, weeks, cycles=200_000, seed=1):
    """Check the formula: draw the demand of the protected weeks for many order cycles."""
    draw, short = Random(seed).gauss, 0.0
    for _ in range(cycles):
        demand = sum(draw(weekly_mean, weekly_sd) for _ in range(weeks))
        short += max(0.0, demand - reorder_point)
    return 1 - short / (cycles * quantity)
