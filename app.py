"""Web page for the joint replenishment tool. Runs on your own computer, for one user at a time."""
import json
from datetime import datetime
from html import escape
from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

from inventory_tools.joint_replenishment import check_input, solve

app = Flask(__name__)
EXAMPLES = json.loads((Path(__file__).parent / "data" / "joint_examples.json").read_text(encoding="utf-8"))
last = {}    # the last input and solution, for the export buttons


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/get_example/<key>")
def get_example(key):
    if key not in EXAMPLES:
        return jsonify({"error": "Unknown example"}), 404
    return jsonify(EXAMPLES[key])


@app.route("/solve", methods=["POST"])
def solve_route():
    data = request.get_json(silent=True)
    error = check_input(data)
    if error:
        return jsonify({"error": error}), 400
    solution = solve(data["A"], data["r"], data["items"])
    last.update(input=data, solution=solution, time=datetime.now())
    return jsonify(solution)


def download(text, kind, name):
    return send_file(BytesIO(text.encode("utf-8")), mimetype=kind, as_attachment=True,
                     download_name=f"{name}_{last['time']:%Y%m%d_%H%M%S}.{kind.split('/')[1]}")


@app.route("/export/json")
def export_json():
    if not last:
        return "Solve a problem first", 404
    return download(json.dumps({"input": last["input"], "solution": last["solution"]}, indent=2), "application/json", "plan")


@app.route("/export/html")
def export_html():
    if not last:
        return "Solve a problem first", 404
    data, s = last["input"], last["solution"]
    rows = "".join(f"<tr><td>{escape(str(x['id']))}</td><td>{x['m']}</td><td>{x['cycleTime']:.4f}</td><td>{x['orderQuantity']:,.1f}</td>"
                   f"<td>{x['avgInventory']:,.1f}</td><td>${x['setupCost']:,.2f}</td><td>${x['holdingCost']:,.2f}</td></tr>" for x in s["itemResults"])
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Joint replenishment plan</title><style>
body{{font-family:Arial,sans-serif;margin:40px}}table{{border-collapse:collapse}}th,td{{border:1px solid #ccc;padding:8px 12px;text-align:left}}</style></head>
<body><h1>Joint replenishment plan</h1><p>{escape(str(data.get('instance_name', 'Unnamed')))}, {last['time']:%Y-%m-%d %H:%M}</p>
<p>Order the family every <b>{s['T_star']:.4f}</b> time units. Total cost: <b>${s['totalCost']:,.2f}</b> per time unit.</p>
<table><tr><th>Item</th><th>Joins every m-th order</th><th>Cycle time</th><th>Order quantity</th><th>Average stock</th><th>Setup cost</th><th>Holding cost</th></tr>{rows}</table></body></html>"""
    return download(page, "text/html", "report")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
