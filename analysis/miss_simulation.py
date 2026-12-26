"""How often each conclusion fails if codes of 0 are wrong at a given miss rate (25 Dec 2026).

    python analysis/miss_simulation.py

Each applicable code of 0 is turned into 1 independently with probability r (codes of 1 and NA are left as they
are); 20,000 runs per rate, numpy seed 20261225. A threshold conclusion fails when the share of documents coded 1
reaches one in ten; the completeness conclusion fails when the median share of applicable scored items stated
reaches one third. Writes data/miss_simulation.json.
"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RATES = [0.02, 0.05, 0.10, 0.15, 0.20]
RUNS = 20000
ITEMS = {"I2": "run order", "I8": "governor", "I9": "background", "I5": "latency distribution"}


def main():
    codes = list(csv.DictReader(open(ROOT / "data" / "codes_final.csv")))
    scored = [f"I{i}" for i in range(1, 14)]
    M = np.array([[1 if r[i] == "1" else (0 if r[i] == "0" else -1) for i in scored] for r in codes])
    app = M >= 0
    zero = M == 0
    rng = np.random.default_rng(20261225)
    out = {"rates": RATES, "runs": RUNS, "fail": {}}
    for r in RATES:
        res = {k: 0 for k in list(ITEMS) + ["median"]}
        for _ in range(RUNS):
            flip = (rng.random(M.shape) < r) & zero
            S = (M == 1) | flip
            for it in ITEMS:
                j = scored.index(it)
                n = app[:, j].sum()
                res[it] += (S[:, j].sum() / n) >= 0.10
            share = (S & app).sum(axis=1) / app.sum(axis=1)
            res["median"] += np.median(share) >= 1 / 3
        out["fail"][str(r)] = {k: v / RUNS for k, v in res.items()}
        print(r, {k: round(v / RUNS, 3) for k, v in res.items()})
    (ROOT / "data" / "miss_simulation.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
