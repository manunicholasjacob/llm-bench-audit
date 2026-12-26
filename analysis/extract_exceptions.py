"""List every matched sentence of every exception (code 0 with a search-pattern match) for review under
corpus/EXCEPTION_RULE.md. Writes corpus/exceptions/batch_<k>.json (cells split into batches) and
corpus/exceptions/all_matches.csv.

    python analysis/extract_exceptions.py [n_batches]
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sentence_at(raw, start, end):
    a = max(raw.rfind(". ", 0, start), raw.rfind("\n\n", 0, start), start - 300)
    b_candidates = [x for x in (raw.find(". ", end), raw.find("\n\n", end)) if x != -1]
    b = min(b_candidates + [end + 300])
    s = raw[a + 1:b + 1]
    return re.sub(r"\s+", " ", s).strip()[:450]


def refs_start(raw):
    m = None
    for m_ in re.finditer(r"\n\s*(references|bibliography)\s*\n", raw, re.I):
        m = m_
    return m.start() if m else len(raw)


def main(nb=6):
    if (ROOT / "corpus" / "exceptions" / "all_matches.csv").exists() and "--force" not in sys.argv:
        raise SystemExit("corpus/exceptions/ already holds the published matches; pass --force to rebuild them")
    terms = json.loads((ROOT / "data" / "search_terms.json").read_text(encoding="utf-8"))
    cells = [r for r in csv.DictReader(open(ROOT / "data" / "mechanical_cells.csv", encoding="utf-8"))
             if r["status"] in ("exception", "resolved")]
    out, flat = [], []
    for r in cells:
        d, it = r["doc_id"], r["item"]
        raw = (ROOT / "corpus" / "fulltext" / f"{d}.txt").read_text(encoding="utf-8", errors="replace")
        rs = refs_start(raw)
        keys = [it] if it in terms else ([it + "_format", it + "_size"] if it == "I11" else [it + "_input", it + "_output"])
        sents, seen = [], set()
        for k in keys:
            for p in terms[k]:
                for m in re.finditer(p, raw, re.I):
                    s = sentence_at(raw, m.start(), m.end())
                    key = (k, s)
                    if key in seen:
                        continue
                    seen.add(key)
                    sents.append({"n": len(sents) + 1, "part": k, "match": m.group(0), "after_references": m.start() > rs,
                                  "sentence": s})
                    flat.append([d, it, len(sents), k, m.group(0), m.start() > rs, s])
        out.append({"doc_id": d, "item": it, "sentences": sents})
    with open(ROOT / "corpus" / "exceptions" / "all_matches.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id", "item", "n", "pattern_part", "match", "after_references", "sentence"])
        w.writerows(flat)
    out.sort(key=lambda c: (c["doc_id"], c["item"]))
    for k in range(nb):
        part = out[k::nb]
        (ROOT / "corpus" / "exceptions" / f"batch_{k + 1}.json").write_text(json.dumps(part, indent=1, ensure_ascii=False), encoding="utf-8")
        print(k + 1, len(part), "cells", sum(len(c["sentences"]) for c in part), "sentences")
    print("total sentences", len(flat), "after references", sum(1 for f in flat if f[5]))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 6)
