"""Recalculate the results in the README and draw the graphs in docs/. Needs matplotlib."""
import csv
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from inventory_tools.lot_sizing import compare
from inventory_tools.quantity_discounts import best_order, price_for, yearly_cost
from inventory_tools.reorder_point import fill_rate, reorder_point

HERE = Path(__file__).parent
INK, SOFT, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 13, "axes.edgecolor": "#bbbbbb",
                     "xtick.color": SOFT, "ytick.color": SOFT, "axes.labelcolor": SOFT})


def canvas(title, subtitle, note, left=0.09):
    fig, ax = plt.subplots(figsize=(12, 6.75), dpi=150)
    fig.subplots_adjust(left=left, right=0.95, top=0.80, bottom=0.15)
    fig.text(0.04, 0.925, title, fontsize=22, fontweight="bold", color=INK)
    fig.text(0.04, 0.868, subtitle, fontsize=14, color=SOFT)
    fig.text(0.04, 0.03, note, fontsize=11.5, color=SOFT)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    return fig, ax


def ordering_rules():
    extra = {}
    with open(HERE / "data" / "demand_scenarios.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        result = compare([int(r[f"m{i}"]) for i in range(1, 13)], float(r["order_cost"]), float(r["unit_cost"]) * float(r["monthly_hold_rate"]))
        low = result["Wagner-Whitin (optimum)"]["total"]
        for name, v in result.items():
            extra.setdefault(name, []).append(100 * (v["total"] / low - 1))
    print(f"Average extra cost over the optimum, {len(rows)} scenarios")
    for name, values in sorted(extra.items(), key=lambda x: mean(x[1])):
        print(f"  {name:26s}{mean(values):8.2f}%   worst {max(values):8.1f}%   optimal in {sum(v < 0.005 for v in values)}")
    shown = sorted(((mean(v), k) for k, v in extra.items() if k not in ("Wagner-Whitin (optimum)", "One order a year")), reverse=True)
    fig, ax = canvas("Simple ordering rules come close to the optimum",
                     f"Average extra cost compared with the exact optimum (Wagner-Whitin), {len(rows)} generated demand scenarios",
                     f"One single order for the whole year is not shown: it cost {mean(extra['One order a year']) / 100 + 1:.0f} times the optimum on average.", 0.235)
    ax.barh(range(len(shown)), [v for v, _ in shown], height=0.4, color=BLUE)
    ax.set_yticks(range(len(shown)), [k for _, k in shown], color=INK, fontsize=14)
    ax.tick_params(length=0)
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])
    ax.set_xlim(0, 19)
    for i, (v, _) in enumerate(shown):
        ax.text(v + 0.2, i, f"{v:.1f}%", va="center", color=INK, fontsize=14, fontweight="bold")
    fig.savefig(HERE / "docs" / "ordering-rules.png")


def waiting_week():
    week, sd, quantity = 1000 / 52, 10, 500
    points = {weeks: reorder_point(0.99, quantity, week, sd, weeks) for weeks in (5, 4)}
    print(f"Reorder point for a 99% fill rate: {points[5]:.1f}, with a one-week wait {points[4]:.1f}")
    fig, ax = canvas(f"A one-week wait cuts the reorder point from {points[5]:.0f} to {points[4]:.0f} units",
                     "Share of demand met on time (fill rate) for each reorder point",
                     "Order size 500, 1,000 units a year, 5-week lead time, normally distributed demand.")
    x = [50 + i / 4 for i in range(361)]
    for weeks, color in ((4, ORANGE), (5, BLUE)):
        ax.plot(x, [100 * fill_rate(s, quantity, week, sd, weeks) for s in x], color=color, lw=2.4)
    ax.axhline(99, color=SOFT, lw=1.5, ls=(0, (6, 4)))
    ax.text(50.5, 99.12, "Target 99%", va="bottom", color=SOFT)
    for weeks, color in ((4, ORANGE), (5, BLUE)):
        ax.plot([points[weeks]], [99], "o", ms=11, color=color, mec="white", mew=2, zorder=5)
        ax.text(points[weeks], 98.55, f"  {points[weeks]:.0f} units", va="top", color=INK, fontsize=14, fontweight="bold")
    line = dict(arrowstyle="-", color="#999999", lw=1)
    ax.annotate("Customers accept\na one-week wait", (66, 100 * fill_rate(66, quantity, week, sd, 4)), (53, 97.9), color=INK, arrowprops=line)
    ax.annotate("No waiting allowed", (80, 100 * fill_rate(80, quantity, week, sd, 5)), (86, 95.2), color=INK, arrowprops=line)
    ax.grid(axis="y", color=GRID)
    ax.set(xlabel="Reorder point (units)", ylabel="Fill rate (%)", xlim=(50, 140), ylim=(90.5, 100.3))
    fig.savefig(HERE / "docs" / "reorder-point.png")


def discounts():
    demand, order_cost, rate, tiers = 100, 45, 0.20, [(1, 120), (50, 115), (100, 110)]
    best, _ = best_order(demand, order_cost, rate, tiers)
    print(f"Discounts: order {best['quantity']:.0f} at ${best['price']}, ${best['cost']:,.0f} a year")
    fig, ax = canvas(f"With supplier discounts, ordering {best['quantity']:.0f} at a time is cheapest", "Total cost per year for each order size",
                     "100 units a year, $45 per order, 20% yearly holding cost. Costs below 5 units per order are not shown.")
    for (start, price), end in zip(tiers, (50, 100, 201)):
        q = [max(start, 5) + i / 10 for i in range(int((end - max(start, 5)) * 10))]
        ax.plot(q, [yearly_cost(x, demand, order_cost, rate, price_for(x, tiers)) for x in q], color=BLUE, lw=2.4)
        ax.text((start + end) / 2, 13230, f"${price} each", ha="center", color=SOFT)
    for x in (50, 100):
        ax.axvline(x, color=GRID, lw=1.5, zorder=0)
    ax.plot([best["quantity"]], [best["cost"]], "o", ms=12, color=BLUE, mec="white", mew=2, zorder=5)
    ax.text(best["quantity"] + 4, best["cost"] - 75, f"Order {best['quantity']:.0f}: ${best['cost']:,.0f} a year", color=INK, fontsize=14, fontweight="bold", va="top")
    ax.grid(axis="y", color=GRID)
    ax.set(xlabel="Units per order", ylabel="Cost per year", xlim=(0, 200), ylim=(11900, 13320))
    ax.yaxis.set_major_formatter(lambda v, _: f"${v:,.0f}")
    fig.savefig(HERE / "docs" / "discounts.png")


if __name__ == "__main__":
    ordering_rules()
    waiting_week()
    discounts()
