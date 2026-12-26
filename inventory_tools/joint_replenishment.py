"""Joint replenishment: several items share one supplier order.

Every order costs A, plus a_i for each item in it. The family is ordered every T years and
item i joins every m_i-th order. Goal: the T and whole numbers m_i with the lowest yearly cost

    A/T + sum(a_i / (m_i T)) + sum(r v_i D_i m_i T / 2)

For a given T the best m_i can be found item by item: it is the smallest m with
m (m + 1) >= 2 a_i / (r v_i D_i T^2). So the best set of m only changes at known values of T.
The search walks through those values from large T to small T, and for each set of m it uses the
best T directly. It stops when A/T alone costs more than the best plan found, so the result is exact.
"""
from heapq import heapify, heapreplace
from math import inf, sqrt


def check_input(data):
    """Return an error message, or None if the data can be used."""
    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != inf

    if not isinstance(data, dict):
        return "The file must hold one JSON object"
    if not number(data.get("A")) or data["A"] <= 0:
        return "Major setup cost A must be a positive number"
    if not number(data.get("r")) or data["r"] <= 0:
        return "Carrying charge r must be a positive number"
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return "At least one item is required"
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict) or "id" not in item:
            return f"Item {i} has no id"
        if not number(item.get("a")) or item["a"] < 0:
            return f"Item {item['id']}: minor setup cost a must be zero or more"
        if not number(item.get("D")) or item["D"] <= 0:
            return f"Item {item['id']}: demand D must be a positive number"
        if not number(item.get("v")) or item["v"] <= 0:
            return f"Item {item['id']}: unit value v must be a positive number"
    return None


def best_cycle(A, r, items, m):
    """Best T for a fixed set of m, and its cost."""
    setup = A + sum(x["a"] / k for x, k in zip(items, m))
    hold = sum(r * x["v"] * x["D"] * k for x, k in zip(items, m)) / 2
    return sqrt(setup / hold), 2 * sqrt(setup * hold)


def solve(A, r, items):
    def change_point(i, k):
        """T below which item i should go from k to k + 1."""
        x = items[i]
        return sqrt(2 * x["a"] / (r * x["v"] * x["D"] * k * (k + 1)))

    m = [1] * len(items)
    T, cost = best_cycle(A, r, items, m)
    best = (cost, T, m[:])
    queue = [(-change_point(i, 1), i) for i in range(len(items))]
    heapify(queue)
    while -queue[0][0] > A / best[0]:
        i = queue[0][1]
        m[i] += 1
        heapreplace(queue, (-change_point(i, m[i]), i))
        T, cost = best_cycle(A, r, items, m)
        if cost < best[0]:
            best = (cost, T, m[:])

    cost, T, m = best
    rows = []
    for x, k in zip(items, m):
        stock = x["D"] * k * T / 2
        rows.append({"id": x["id"], "m": k, "cycleTime": k * T, "orderQuantity": 2 * stock, "avgInventory": stock,
                     "setupCost": x["a"] / (k * T), "holdingCost": r * x["v"] * stock})
    holding = sum(x["holdingCost"] for x in rows)
    return {"T_star": T, "m": m, "totalCost": cost, "setupCost": cost - holding, "holdingCost": holding, "itemResults": rows}
