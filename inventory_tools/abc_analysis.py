"""ABC analysis: rank items by yearly value, so the few important ones get the most control."""


def classify(items, a_limit=80.0, b_limit=95.0):
    """items: list of (name, units per year, unit cost). Returns rows sorted by yearly value.

    A = items inside the first 80% of the yearly value, B = the next 15%, C = the rest.
    """
    rows = sorted(({"item": n, "value": u * c} for n, u, c in items), key=lambda r: -r["value"])
    total, running = sum(r["value"] for r in rows), 0.0
    for r in rows:
        running += r["value"]
        r["share"], r["cumulative"] = 100 * r["value"] / total, 100 * running / total
        r["class"] = "A" if r["cumulative"] <= a_limit else "B" if r["cumulative"] <= b_limit else "C"
    return rows
