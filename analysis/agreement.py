"""Test-retest agreement between pass 1 and the blind pass 2 (PROTOCOL.md, "Coding").

    python analysis/agreement.py

Writes data/agreement_items.csv (per item), data/agreement_summary.json (pooled) and
data/disagreements.csv (every cell where the passes differ, with both evidence spans) for reconciliation.
Cohen's kappa treats the three categories 1, 0, NA as nominal.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [f"I{i}" for i in range(1, 16)]


def kappa(pairs):
    n = len(pairs)
    if n == 0:
        return float("nan")
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main():
    ids = [r["doc_id"] for r in csv.DictReader(open(ROOT / "data" / "pass2_sample.csv"))]
    p1 = {i: load(ROOT / "corpus" / "coding" / "pass1" / f"{i}.json") for i in ids}
    p2 = {i: load(ROOT / "corpus" / "coding" / "pass2" / f"{i}.json") for i in ids}
    rows, allpairs, dis = [], [], []
    for it in ITEMS:
        pairs = [(str(p1[i]["items"][it]["code"]), str(p2[i]["items"][it]["code"])) for i in ids]
        allpairs += pairs
        agree = sum(a == b for a, b in pairs)
        rows.append({"item": it, "n": len(pairs), "agree": agree, "pct": round(100 * agree / len(pairs), 1),
                     "kappa": round(kappa(pairs), 3)})
        for i in ids:
            a, b = p1[i]["items"][it], p2[i]["items"][it]
            if str(a["code"]) != str(b["code"]):
                dis.append({"doc_id": i, "item": it, "pass1": a["code"], "pass2": b["code"],
                            "pass1_evidence": a.get("evidence", ""), "pass1_location": a.get("location", ""),
                            "pass2_evidence": b.get("evidence", ""), "pass2_location": b.get("location", "")})
    with open(ROOT / "data" / "agreement_items.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(ROOT / "data" / "disagreements.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dis[0]) if dis else ["doc_id"])
        w.writeheader()
        w.writerows(dis)
    agree = sum(a == b for a, b in allpairs)
    summ = {"docs": len(ids), "cells": len(allpairs), "agree": agree,
            "pct": round(100 * agree / len(allpairs), 1), "kappa_pooled": round(kappa(allpairs), 3),
            "disagreements": len(dis)}
    (ROOT / "data" / "agreement_summary.json").write_text(json.dumps(summ, indent=1))
    for r in rows:
        print(r)
    print(summ)


if __name__ == "__main__":
    main()
