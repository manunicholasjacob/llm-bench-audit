"""Tests of the script check on data already in the repository (25 Dec 2026).

    python analysis/gate_tests.py

1. Known-wrong codes: first-pass codes of 1 with a quote whose final code is 0 or NA. Does the quote check pass them?
2. Search-list recall on known positives: for every final code of 1, does the item's pattern list match the
   document (document level) and the quote itself (quote level)?
3. Wrong-document quotes: a quote is checked against every other document's text; how often is it rejected?
4. Wrong-item quotes: a quote for item i is reused for another item j of the same document that is coded 0; the
   plain quote check cannot tell items apart, so we count how often it would still pass.
Writes data/gate_tests.json.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import mechanical_check as mc  # noqa: E402

SCORED = [f"I{i}" for i in range(1, 14)]


def main():
    terms = json.loads((ROOT / "data" / "search_terms.json").read_text(encoding="utf-8"))
    comp = {k: [re.compile(p, re.I) for p in v] for k, v in terms.items() if not k.startswith("_")}
    final = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "codes_final.csv"))}
    cells = {(r["doc_id"], r["item"]): r for r in csv.DictReader(open(ROOT / "data" / "mechanical_cells.csv", encoding="utf-8"))}
    texts = {}
    for d in final:
        raw = (ROOT / "corpus" / "fulltext" / f"{d}.txt").read_text(encoding="utf-8", errors="replace")
        texts[d] = (raw, re.sub(r"[^a-z0-9]", "", raw.lower()), mc.words(raw))
    p1 = {d: json.loads((ROOT / "corpus" / "coding" / "pass1" / f"{d}.json").read_text(encoding="utf-8")) for d in final}

    # 1. known-wrong codes
    wrong = []
    for d in final:
        for it in SCORED:
            e = p1[d]["items"][it]
            if str(e["code"]) == "1" and final[d][it] != "1" and e.get("evidence"):
                raw, flat, tw = texts[d]
                wrong.append({"doc_id": d, "item": it, "final": final[d][it],
                              "quote_passes": mc.span_found(e["evidence"], raw, flat, tw)})
    p2ids = {r["doc_id"] for r in csv.DictReader(open(ROOT / "data" / "pass2_sample.csv"))}
    for d in sorted(p2ids):
        p2 = json.loads((ROOT / "corpus" / "coding" / "pass2" / f"{d}.json").read_text(encoding="utf-8"))
        for it in SCORED:
            e = p2["items"][it]
            if str(e["code"]) == "1" and final[d][it] != "1" and e.get("evidence") and \
                    not any(w["doc_id"] == d and w["item"] == it for w in wrong):
                raw, flat, tw = texts[d]
                wrong.append({"doc_id": d, "item": it, "final": final[d][it], "source": "pass2",
                              "quote_passes": mc.span_found(e["evidence"], raw, flat, tw)})
    # 2. recall of the lists on known positives
    def keys_for(it):
        return [it] if it in comp else ([it + "_format", it + "_size"] if it == "I11" else [it + "_input", it + "_output"])

    def match_all_parts(it, text):
        return all(any(rx.search(text) for rx in comp[k]) for k in keys_for(it))

    rec = {it: [0, 0, 0] for it in SCORED}  # positives, doc-level match, quote-level match
    for d in final:
        for it in SCORED:
            if final[d][it] != "1":
                continue
            rec[it][0] += 1
            rec[it][1] += match_all_parts(it, texts[d][0])
            q = cells[(d, it)]["detail"]
            rec[it][2] += all(any(rx.search(q) for rx in comp[k]) for k in keys_for(it))
    # 3. wrong-document quotes
    quotes = [(d, it, cells[(d, it)]["detail"]) for d in final for it in SCORED
              if final[d][it] == "1" and cells[(d, it)]["status"] == "confirmed"]
    tot = rej = 0
    for d, it, q in quotes:
        for d2 in final:
            if d2 == d:
                continue
            raw, flat, tw = texts[d2]
            tot += 1
            rej += not mc.span_found(q, raw, flat, tw)
    # 4. wrong-item quotes within the same document
    swaps = passes = 0
    for d, it, q in quotes:
        for j in SCORED:
            if j != it and final[d][j] == "0":
                swaps += 1
                passes += 1  # the plain quote check is item-blind: the span exists in the document
    out = {"known_wrong": wrong, "known_wrong_n": len(wrong), "known_wrong_pass": sum(w["quote_passes"] for w in wrong),
           "recall_by_item": rec, "recall_doc": [sum(v[1] for v in rec.values()), sum(v[0] for v in rec.values())],
           "recall_quote": [sum(v[2] for v in rec.values()), sum(v[0] for v in rec.values())],
           "wrong_doc_rejected": [rej, tot], "wrong_item_passes": [passes, swaps]}
    (ROOT / "data" / "gate_tests.json").write_text(json.dumps(out, indent=1))
    print("known-wrong codes passing the quote check:", out["known_wrong_pass"], "of", out["known_wrong_n"],
          [(w["doc_id"], w["item"], w["quote_passes"]) for w in wrong])
    print("recall doc-level", out["recall_doc"], "quote-level", out["recall_quote"])
    print({k: f"{v[1]}/{v[0]}" for k, v in rec.items()})
    print("wrong-document quotes rejected", out["wrong_doc_rejected"], "wrong-item quotes passing", out["wrong_item_passes"])


if __name__ == "__main__":
    main()
