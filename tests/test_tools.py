"""Run with: python -m unittest"""
import csv
import json
import unittest
from itertools import product
from pathlib import Path
from random import Random

from inventory_tools import joint_replenishment as joint
from inventory_tools import lot_sizing as lots
from inventory_tools.abc_analysis import classify
from inventory_tools.quantity_discounts import best_order, price_for, yearly_cost
from inventory_tools.reorder_point import fill_rate, reorder_point, simulate_fill_rate

DATA = Path(__file__).parents[1] / "data"
YEAR = [50, 70, 100, 120, 110, 100, 100, 80, 120, 70, 60, 40]


def every_plan(months):
    """All ways to split the months into orders."""
    if months == 0:
        yield []
    for first in range(1, months + 1):
        for rest in every_plan(months - first):
            yield [first] + rest


class LotSizing(unittest.TestCase):
    def test_base_case(self):
        cost = {k: round(v["total"], 2) for k, v in lots.compare(YEAR, 20, 0.04).items()}
        self.assertEqual(cost["Wagner-Whitin (optimum)"], 118.0)
        self.assertEqual(cost["Silver-Meal"], 122.0)
        self.assertEqual(cost["Order every month"], 240.0)
        self.assertEqual(cost["One order a year"], 234.4)

    def test_optimum_against_every_possible_plan(self):
        rnd = Random(3)
        for _ in range(40):
            demand = [rnd.randint(0, 150) for _ in range(9)]
            order_cost, hold_cost = rnd.uniform(10, 200), rnd.uniform(0.05, 3)
            cheapest = min(lots.plan_cost(demand, order_cost, hold_cost, p)["total"] for p in every_plan(9))
            found = lots.plan_cost(demand, order_cost, hold_cost, lots.wagner_whitin(demand, order_cost, hold_cost))["total"]
            self.assertAlmostEqual(found, cheapest, places=6)

    def test_no_rule_beats_the_optimum(self):
        with open(DATA / "demand_scenarios.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 200)
        for r in rows:
            demand = [int(r[f"m{i}"]) for i in range(1, 13)]
            result = lots.compare(demand, float(r["order_cost"]), float(r["unit_cost"]) * float(r["monthly_hold_rate"]))
            low = result["Wagner-Whitin (optimum)"]["total"]
            for v in result.values():
                self.assertEqual(sum(v["plan"]), 12)
                self.assertGreaterEqual(v["total"], low - 1e-9)


class JointReplenishment(unittest.TestCase):
    def test_four_items(self):
        d = json.loads((DATA / "joint_four_items.json").read_text(encoding="utf-8"))
        s = joint.solve(d["A"], d["r"], d["items"])
        self.assertEqual(s["m"], [1, 1, 4, 3])
        self.assertAlmostEqual(s["T_star"], 0.0762, places=4)
        self.assertAlmostEqual(s["totalCost"], 2067.65, places=2)
        self.assertAlmostEqual(s["setupCost"] + s["holdingCost"], s["totalCost"], places=6)

    def test_against_every_combination(self):
        rnd = Random(5)
        for _ in range(60):
            items = [{"id": k, "a": rnd.uniform(0, 60), "D": rnd.uniform(20, 50000), "v": rnd.uniform(1, 50)} for k in range(3)]
            A, r = rnd.uniform(5, 150), rnd.uniform(0.05, 0.4)
            s = joint.solve(A, r, items)
            cheapest = min(joint.best_cycle(A, r, items, m)[1] for m in product(range(1, 26), repeat=3))
            self.assertLessEqual(s["totalCost"], cheapest + 1e-9)
            if max(s["m"]) <= 25:
                self.assertAlmostEqual(s["totalCost"], cheapest, places=6)

    def test_bad_input_is_refused(self):
        good = {"A": 40, "r": 0.2, "items": [{"id": "x", "a": 5, "D": 10, "v": 2}]}
        self.assertIsNone(joint.check_input(good))
        for bad in (None, [], {**good, "A": 0}, {**good, "A": "40"}, {**good, "items": []}, {**good, "r": float("nan")},
                    {**good, "items": [{"id": "x", "a": 5, "D": -1, "v": 2}]}, {**good, "items": [{"a": 5, "D": 1, "v": 2}]}):
            self.assertIsInstance(joint.check_input(bad), str)


class ReorderPoint(unittest.TestCase):
    def test_waiting_week(self):
        week = 1000 / 52
        self.assertAlmostEqual(reorder_point(0.99, 500, week, 10, 5), 105.5, places=1)
        self.assertAlmostEqual(reorder_point(0.99, 500, week, 10, 4), 83.8, places=1)

    def test_formula_against_simulation(self):
        week = 1000 / 52
        for point, weeks in ((105.5, 5), (83.8, 4), (60, 4)):
            self.assertAlmostEqual(simulate_fill_rate(point, 500, week, 10, weeks), fill_rate(point, 500, week, 10, weeks), places=3)


class Discounts(unittest.TestCase):
    def test_against_every_quantity(self):
        rnd = Random(7)
        for _ in range(200):
            tiers = [(1, 120.0), (rnd.randint(20, 80), 115.0), (rnd.randint(81, 200), 108.0)]
            demand, order_cost, rate = rnd.uniform(50, 3000), rnd.uniform(5, 200), rnd.uniform(0.05, 0.4)
            best, _ = best_order(demand, order_cost, rate, tiers)
            cheapest = min(yearly_cost(q, demand, order_cost, rate, price_for(q, tiers)) for q in range(1, 1500))
            self.assertLessEqual(best["cost"], cheapest + 1e-9)

    def test_plywood_example(self):
        best, _ = best_order(100, 45, 0.20, [(1, 120), (50, 115), (100, 110)])
        self.assertEqual((best["quantity"], best["cost"]), (100, 12145))


class ABC(unittest.TestCase):
    def test_items(self):
        with open(DATA / "items.csv", encoding="utf-8") as f:
            rows = classify([(r["item"], float(r["units_per_year"]), float(r["unit_cost"])) for r in csv.DictReader(f)])
        self.assertEqual("".join(r["item"] for r in rows if r["class"] == "A"), "DAEB")
        self.assertAlmostEqual(rows[-1]["cumulative"], 100)


if __name__ == "__main__":
    unittest.main()
