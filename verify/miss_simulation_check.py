"""Second route for data/miss_simulation.json: exact binomial tails for the threshold conclusions and an
independent Monte Carlo (Python's random module, different seed, per-document loop) for the median.

    python verify/miss_simulation_check.py
"""
import csv
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sim = json.loads((ROOT / "data" / "miss_simulation.json").read_text())
codes = list(csv.DictReader(open(ROOT / "data" / "codes_final.csv")))


def tail(n0, need, r):
    return sum(math.comb(n0, x) * r ** x * (1 - r) ** (n0 - x) for x in range(need, n0 + 1))


worst = 0.0
for r in sim["rates"]:
    row = {}
    for it in ("I2", "I8", "I9", "I5"):
        v = [c[it] for c in codes if c[it] != "NA"]
        k, n = v.count("1"), len(v)
        need = math.ceil(0.10 * n - 1e-12) - k
        exact = tail(n - k, max(need, 0), r)
        row[it] = round(exact, 3)
        worst = max(worst, abs(exact - sim["fail"][str(r)][it]))
    rnd = random.Random(7)
    hits = 0
    runs = 4000
    for _ in range(runs):
        shares = []
        for c in codes:
            vals = [c[f"I{i}"] for i in range(1, 14) if c[f"I{i}"] != "NA"]
            s = sum(1 for x in vals if x == "1" or (x == "0" and rnd.random() < r))
            shares.append(s / len(vals))
        shares.sort()
        med = (shares[29] + shares[30]) / 2
        hits += med >= 1 / 3
    row["median"] = round(hits / runs, 3)
    print(r, "second route", row, "first route", {k: round(v, 3) for k, v in sim["fail"][str(r)].items()})
print("largest difference on threshold items:", round(worst, 4))
