"""Agreement between the coding and a blind recode of all 60 documents by a second model (26 Dec 2026).

    python analysis/second_model_agreement.py

Second model: Claude Sonnet 5.6 (claude-sonnet-5-6), records in corpus/coding/second_model/, instructions in
corpus/SECOND_MODEL_INSTRUCTIONS.md, codebook with clarifications in corpus/SECOND_MODEL_CODEBOOK.md. It saw no
earlier code. Compared with (a) the first-pass codes and (b) the corrected codes as they stood before the recode
(data/codes_before_recode.csv). Scored items I1 to I13; categories 1, 0, NA. Writes data/second_model_agreement.json.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [f"I{i}" for i in range(1, 14)]


def kappa(p):
    n = len(p)
    po = sum(a == b for a, b in p) / n
    ca, cb = Counter(a for a, _ in p), Counter(b for _, b in p)
    pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
    return po, (po - pe) / (1 - pe) if pe < 1 else None


def median(v):
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def comp(t):
    return median([sum(r[i] == "1" for i in ITEMS) / sum(r[i] != "NA" for i in ITEMS) for r in t.values()])


def main():
    read = lambda f: {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / f, encoding="utf-8"))}
    first, before, final = read("codes_pass1.csv"), read("codes_before_recode.csv"), read("codes_final.csv")
    sec = {}
    for d in final:
        j = json.loads((ROOT / "corpus" / "coding" / "second_model" / f"{d}.json").read_text(encoding="utf-8"))
        sec[d] = {i: str(j["items"][i]["code"]) for i in ITEMS}
    out = {}
    for name, t in (("first_pass", first), ("corrected", before)):
        pairs = {i: [(t[d][i], sec[d][i]) for d in final] for i in ITEMS}
        allp = [p for i in ITEMS for p in pairs[i]]
        po, k = kappa(allp)
        out[name] = {"cells": len(allp), "agree": sum(a == b for a, b in allp), "pct": 100 * po, "kappa": k,
                     "table": {f"{a}/{b}": n for (a, b), n in sorted(Counter(allp).items())},
                     "items": {i: {"agree": sum(a == b for a, b in pairs[i]), "n": 60, "kappa": kappa(pairs[i])[1]}
                               for i in ITEMS}}
    dis = [(d, i) for d in final for i in ITEMS if before[d][i] != sec[d][i]]
    out["disagreements"] = len(dis)
    out["disagreements_changed"] = sum(final[d][i] != before[d][i] for d, i in dis)
    out["changed_total"] = sum(final[d][i] != before[d][i] for d in final for i in ITEMS)
    out["zeros_before"] = sum(before[d][i] == "0" for d in final for i in ITEMS)
    out["zeros_read_as_one"] = sum(before[d][i] == "0" and sec[d][i] == "1" for d in final for i in ITEMS)
    out["zeros_changed_to_one"] = sum(before[d][i] == "0" and final[d][i] == "1" for d in final for i in ITEMS)
    either = {d: {i: "1" if "1" in (final[d][i], sec[d][i]) else final[d][i] for i in ITEMS} for d in final}
    out["median"] = {"first_pass": comp(first), "before": comp(before), "final": comp(final), "second_model": comp(sec),
                     "either_model": comp(either)}
    out["either_counts"] = {i: [sum(either[d][i] == "1" for d in final), sum(either[d][i] != "NA" for d in final)]
                            for i in ITEMS}
    (ROOT / "data" / "second_model_agreement.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ("first_pass", "corrected")}, indent=1))
    for n in ("first_pass", "corrected"):
        print(n, out[n]["agree"], out[n]["cells"], round(out[n]["pct"], 1), round(out[n]["kappa"], 3), out[n]["table"])


if __name__ == "__main__":
    main()
