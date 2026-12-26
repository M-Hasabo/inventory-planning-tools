# Inventory planning tools

Five small Python tools that answer everyday stock questions: which items matter most, how much to order, when to order, and which items to order together.

![Web app for joint replenishment](docs/web-app.png)

## What each tool does

| Question | Tool | File |
|---|---|---|
| Which items need the most control? | ABC analysis | `inventory_tools/abc_analysis.py` |
| Is a bigger order worth the discount? | Order size with price breaks | `inventory_tools/quantity_discounts.py` |
| How should I order when demand changes every month? | Seven lot sizing rules, compared | `inventory_tools/lot_sizing.py` |
| When should I reorder? | Reorder point for a target fill rate | `inventory_tools/reorder_point.py` |
| Which items should share an order? | Joint replenishment, with a web page | `inventory_tools/joint_replenishment.py`, `app.py` |

## Results

**Simple rules come close to the optimum.** I ran seven ordering rules on 200 demand scenarios. The Silver-Meal rule cost 0.5% more than the exact optimum (Wagner-Whitin) on average, and 9.9% more in its worst case. Ordering every month cost 17% more.

![Ordering rules](docs/ordering-rules.png)

**A short wait saves stock.** If customers accept a one-week wait, the reorder point falls from 106 to 84 units, with the same 99% of demand met on time.

![Reorder point](docs/reorder-point.png)

**A discount can beat the classic order size.** In this example the best choice is 100 units per order, because the lower price is worth more than the extra storage.

![Discounts](docs/discounts.png)

## Run it

```
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and choose an example, or upload `data/joint_four_items.json`.

The five tools themselves need only Python. Flask is for the web page and matplotlib is for the graphs.

```
python -m unittest        # run the tests
python make_graphs.py     # recalculate the results and redraw the graphs
```

## How joint replenishment is solved

Every order has a fixed cost, plus a small cost for each item in it. The tool looks for one order cycle for the whole family, and how often each item joins it.

For a given cycle, the best choice for each item can be found on its own, and it only changes at known cycle lengths. The tool checks the cost between those lengths and stops when the fixed cost alone is higher than the best plan found. The result is exact, and eight items take less than a millisecond. Trying every combination would take far too long.

## How the results are checked

- The lot sizing optimum is compared with every possible plan on small cases.
- Joint replenishment is compared with every combination on three-item cases.
- The fill rate formula is compared with a simulation of 200,000 order cycles.
- The discount tool is compared with every whole order quantity.

## Limits

- The 200 demand scenarios are generated, with a seasonal pattern. They are not company data.
- The other examples are textbook cases.
- Lot sizing assumes that next year's demand is known and that orders arrive at once.
- The web page is for one user on one computer. It is not set up for the internet.

## Background

I started these tools as coursework for Inventory Management at Egypt-Japan University of Science and Technology in 2025, then cleaned them up and added tests. The methods come from *Inventory and Production Management in Supply Chains* by Silver, Pyke and Thomas.

Mohamed A. Hasabo, [LinkedIn](https://linkedin.com/in/mohamed-a-hasabo)

## Licence

MIT, see [LICENSE](LICENSE). You can use and change the code if you keep the copyright notice.
