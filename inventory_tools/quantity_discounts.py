"""Best order size when the supplier lowers the price for bigger orders (all-units discount)."""
from math import sqrt


def yearly_cost(quantity, demand, order_cost, hold_rate, price):
    """Buying + ordering + holding cost per year."""
    return demand * price + demand / quantity * order_cost + quantity / 2 * hold_rate * price


def price_for(quantity, tiers):
    """tiers: list of (smallest quantity, price), smallest first."""
    return [price for start, price in tiers if quantity >= start][-1]


def best_order(demand, order_cost, hold_rate, tiers):
    """Check one candidate per price tier and return the cheapest, plus all candidates.

    The candidate is the tier's EOQ. If that is too small for the tier, use the tier's smallest
    quantity. If it is too big, skip the tier: a cheaper tier already covers that quantity.
    """
    candidates = []
    for i, (start, price) in enumerate(tiers):
        end = tiers[i + 1][0] if i + 1 < len(tiers) else float("inf")
        quantity = max(sqrt(2 * demand * order_cost / (hold_rate * price)), start)
        if quantity < end:
            candidates.append({"price": price, "quantity": quantity,
                               "cost": yearly_cost(quantity, demand, order_cost, hold_rate, price)})
    return min(candidates, key=lambda c: c["cost"]), candidates
