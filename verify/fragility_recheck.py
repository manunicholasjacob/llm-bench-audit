"""Second route for the fragility counts and the exception tallies (written separately from
analysis/mechanical_check.py and analysis/make_paper_inputs.py).

    python verify/fragility_recheck.py
"""
import csv
import glob
import json
import math
from collections import Counter
from pathlib import Path

from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[1]
codes = list(csv.DictReader(open(ROOT / "data" / "codes_final.csv")))
meta = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "sample.csv", encoding="utf-8"))}
sens = json.loads((ROOT / "data" / "sensitivity.json").read_text())
ok = True
for it, key in (("I2", "I2_below_10pct"), ("I8", "I8_below_10pct"), ("I9", "I9_below_10pct"), ("I5", "I5_below_10pct")):
    vals = [r[it] for r in codes if r[it] != "NA"]
    k, n = vals.count("1"), len(vals)
    need = next(f for f in range(n) if (k + f) / n >= 0.10)
    print(it, k, n, "flips", need, "repo", sens[key]["flips_needed"]); ok &= need == sens[key]["flips_needed"]
# median completeness to one third: brute-force greedy over documents ranked by cost
costs = []
for r in codes:
    app = [r[f"I{i}"] for i in range(1, 14) if r[f"I{i}"] != "NA"]
    k, n = app.count("1"), len(app)
    f = 0
    while (k + f) / n < 1 / 3:
        f += 1
    costs.append(f)
costs.sort()
half = len(costs) // 2 + 1
print("median flips", sum(costs[:half]), "repo", sens["median_completeness_reaches_one_third"]["flips_needed"])
ok &= sum(costs[:half]) == sens["median_completeness_reaches_one_third"]["flips_needed"]
# peer vs preprint: minimum flips in either direction in either group
best = 99
for i in range(1, 14):
    it = f"I{i}"
    g = {s: [r[it] for r in codes if meta[r["doc_id"]]["status"] == s and r[it] != "NA"] for s in ("peer-reviewed", "preprint")}
    a = (g["peer-reviewed"].count("1"), len(g["peer-reviewed"]))
    b = (g["preprint"].count("1"), len(g["preprint"]))
    for (k1, n1), (k2, n2) in ((a, b), (b, a)):
        for f in range(1, n1 + 1):
            for kk in (k1 + f, k1 - f):
                if 0 <= kk <= n1 and fisher_exact([[kk, n1 - kk], [k2, n2 - k2]])[1] < 0.05:
                    best = min(best, f)
                    break
            else:
                continue
            break
print("peer flips", best, "repo", sens["peer_vs_preprint_min_flips"]); ok &= best == sens["peer_vs_preprint_min_flips"]
# exception tallies from the raw review files
c, cells, corrected = Counter(), 0, 0
for f in sorted(glob.glob(str(ROOT / "corpus" / "exceptions" / "review_*.json"))):
    for cell in json.load(open(f, encoding="utf-8")):
        cells += 1
        corrected += cell["verdict"] == "becomes_1"
        c.update(s["decision"] for s in cell["sentences"])
print("exception cells", cells, "sentences", sum(c.values()), "corrected", corrected, dict(c))
print("ALL MATCH" if ok else "MISMATCH")
