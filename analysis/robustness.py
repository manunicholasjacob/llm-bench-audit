"""Robustness of the conclusions to the threshold, to clustered coding errors and to sampling (26 Dec 2026).

    python analysis/robustness.py

1. Smallest number of codes of 0 that would have to be 1 to reach other thresholds.
2. Miss-rate simulation with errors clustered by document: each document draws its own miss rate from a Beta
   distribution with mean r and intraclass correlation RHO (10,000 runs per rate).
3. 95% bootstrap interval of the median completeness (documents resampled within the three frames, 20,000 draws) and
   the median weighted by the sampling design (frame size times observed eligible yield, as in analyze.py).
4. Median completeness when the codes the codebook leaves open (data/ambiguous_cells.csv) are read the other way.
Writes data/robustness.json. numpy seed 20261226.
"""
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [f"I{i}" for i in range(1, 14)]
RHO = 0.3


def main():
    codes = list(csv.DictReader(open(ROOT / "data" / "codes_final.csv", encoding="utf-8")))
    M = np.array([[{"1": 1, "0": 0, "NA": -1}[r[i]] for i in ITEMS] for r in codes])
    app, one = M >= 0, M == 1
    n_app, k = app.sum(1), one.sum(1)
    rng = np.random.default_rng(20261226)
    out = {"threshold_counts": {}, "median_threshold_counts": {}, "clustered": {}, "rho": RHO}
    for it in ("I2", "I8", "I9", "I5"):
        j = ITEMS.index(it)
        n, s = int(app[:, j].sum()), int(one[:, j].sum())
        out["threshold_counts"][it] = {str(t): max(0, math.ceil(t * n - 1e-9) - s) for t in (0.05, 0.10, 0.15, 0.20, 0.25)}
    for t in (0.20, 0.25, 1 / 3, 0.40, 0.50):
        need = np.sort(np.maximum(0, np.ceil(t * n_app - 1e-9) - k))
        # the median of 60 is the mean of ranks 30 and 31; lifting 31 documents to t guarantees it, as in mechanical_check.py
        out["median_threshold_counts"][f"{t:.2f}"] = int(need[:31].sum())
    for r in (0.02, 0.05, 0.10, 0.15, 0.20):
        a, b = r * (1 - RHO) / RHO, (1 - r) * (1 - RHO) / RHO
        f = {x: 0 for x in ("median", "I2")}
        for _ in range(10000):
            p = rng.beta(a, b, size=len(codes))[:, None]
            S = one | ((rng.random(M.shape) < p) & app & ~one)
            f["median"] += np.median(S.sum(1) / n_app) >= 1 / 3 - 1e-12
            j = ITEMS.index("I2")
            f["I2"] += S[:, j].sum() / app[:, j].sum() >= 0.10
        out["clustered"][str(r)] = {x: v / 10000 for x, v in f.items()}
    share = k / n_app
    st = np.array([r["doc_id"][0] for r in codes])
    idx = {s: np.where(st == s)[0] for s in "PAG"}
    meds = [np.median(np.concatenate([share[rng.choice(v, len(v))] for v in idx.values()])) for _ in range(20000)]
    out["median"] = float(np.median(share))
    out["median_ci"] = [float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5))]
    ft = list(csv.DictReader(open(ROOT / "data" / "fulltext_outcomes.csv", encoding="utf-8")))
    order = json.loads((ROOT / "data" / "results.json").read_text())["frame_size"]
    scr = list(csv.DictReader(open(ROOT / "corpus" / "screening_log.csv", encoding="utf-8")))
    w = {}
    for s in "PAG":
        elig = sum(r["stratum"] == s and r["eligible"] == "True" for r in ft)
        w[s] = order[s] * elig / sum(r["stratum"] == s for r in scr) / len(idx[s])
    o = np.argsort(share)
    cw = np.cumsum([w[st[i]] for i in o])
    out["median_weighted"] = float(share[o][np.searchsorted(cw, cw[-1] / 2)])
    out["below_one_third_docs"] = int((share < 1 / 3).sum())
    amb = list(csv.DictReader(open(ROOT / "data" / "ambiguous_cells.csv", encoding="utf-8")))
    byid = {r["doc_id"]: r for r in codes}
    for c in amb:
        assert byid[c["doc_id"]][c["item"]] == c["code"], c

    def median_with(cells):
        alt = {(c["doc_id"], c["item"]): c["other_reading"] for c in cells}
        v = [[alt.get((r["doc_id"], i), r[i]) for i in ITEMS] for r in codes]
        return float(np.median([x.count("1") / (len(x) - x.count("NA")) for x in v]))
    ones = [c for c in amb if c["code"] == "1"]
    out["ambiguous"] = {"ones": len(ones), "median_ones_as_zero": median_with(ones), "cells": len(amb),
                        "median_all_other_reading": median_with(amb)}
    (ROOT / "data" / "robustness.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
