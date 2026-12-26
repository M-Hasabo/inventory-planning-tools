"""Lot sizing for one item when demand changes every month.

A plan is a list of whole numbers: how many months each order covers.
[2, 1, 3] means: order now for 2 months, then for 1 month, then for 3 months.

Rules used by every policy: orders arrive at the start of a month, no shortages,
no stock left at the end, and stock used in the month it arrives costs nothing to hold.
"""
from math import sqrt


def plan_cost(demand, order_cost, hold_cost, plan):
    """Cost of a plan. hold_cost = cost of keeping one unit for one month."""
    holding, month = 0.0, 0
    for months in plan:
        holding += sum(k * demand[month + k] * hold_cost for k in range(months))
        month += months
    if month != len(demand):
        raise ValueError("the plan must cover every month exactly once")
    ordering = order_cost * len(plan)
    return {"orders": len(plan), "ordering": ordering, "holding": holding, "total": ordering + holding}


def fixed_order_size(demand, order_cost, hold_cost):
    """Order the EOQ each time, moved to the nearest whole number of months of demand."""
    eoq = sqrt(2 * order_cost * (sum(demand) / len(demand)) / hold_cost)
    plan, month = [], 0
    while month < len(demand):
        choices = range(1, len(demand) - month + 1)
        months = min(choices, key=lambda n: abs(sum(demand[month:month + n]) - eoq))
        plan.append(months)
        month += months
    return plan


def fixed_months(demand, order_cost, hold_cost):
    """Turn the EOQ into a number of months once, then always order for that many months."""
    average = sum(demand) / len(demand)
    months = max(1, round(sqrt(2 * order_cost / (hold_cost * average))))
    full, rest = divmod(len(demand), months)
    return [months] * full + ([rest] if rest else [])


def least_unit_cost(demand, order_cost, hold_cost):
    """For each order, cover the number of months with the lowest cost per unit."""
    plan, month = [], 0
    while month < len(demand):
        best, best_cost, holding, units = 1, float("inf"), 0.0, 0
        for n in range(1, len(demand) - month + 1):
            units += demand[month + n - 1]
            holding += (n - 1) * demand[month + n - 1] * hold_cost
            cost = (order_cost + holding) / units if units else float("inf")
            if cost < best_cost:
                best, best_cost = n, cost
        plan.append(best)
        month += best
    return plan


def silver_meal(demand, order_cost, hold_cost):
    """For each order, add months while the cost per month keeps falling."""
    plan, month = [], 0
    while month < len(demand):
        best, best_cost, holding = 1, float("inf"), 0.0
        for n in range(1, len(demand) - month + 1):
            holding += (n - 1) * demand[month + n - 1] * hold_cost
            cost = (order_cost + holding) / n
            if cost > best_cost:
                break
            best, best_cost = n, cost
        plan.append(best)
        month += best
    return plan


def one_order(demand, order_cost, hold_cost):
    """Buy the whole year at once."""
    return [len(demand)]


def every_month(demand, order_cost, hold_cost):
    """Order each month's demand separately."""
    return [1] * len(demand)


def wagner_whitin(demand, order_cost, hold_cost):
    """The cheapest possible plan (dynamic programming).

    best[j] = lowest cost of covering the first j months. The last order in that
    plan starts at some month i, so best[j] = min over i of best[i] + cost of one order for i..j.
    """
    n = len(demand)
    best, start = [0.0] + [float("inf")] * n, [0] * (n + 1)
    for i in range(n):
        holding = 0.0
        for j in range(i + 1, n + 1):
            holding += (j - 1 - i) * demand[j - 1] * hold_cost
            cost = best[i] + order_cost + holding
            if cost < best[j]:
                best[j], start[j] = cost, i
    plan, j = [], n
    while j > 0:
        plan.append(j - start[j])
        j = start[j]
    return plan[::-1]


POLICIES = {
    "Fixed order size (EOQ)": fixed_order_size,
    "Fixed number of months": fixed_months,
    "Least unit cost": least_unit_cost,
    "Silver-Meal": silver_meal,
    "One order a year": one_order,
    "Order every month": every_month,
    "Wagner-Whitin (optimum)": wagner_whitin,
}


def compare(demand, order_cost, hold_cost):
    """Run every policy on the same data."""
    out = {}
    for name, policy in POLICIES.items():
        plan = policy(demand, order_cost, hold_cost)
        out[name] = {"plan": plan, **plan_cost(demand, order_cost, hold_cost, plan)}
    return out
