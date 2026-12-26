"""Second route for the mechanical check: recompute every cell status without importing
analysis/mechanical_check.py, then compare with data/mechanical_cells.csv and the summary counts.

    python verify/mechanical_recount.py

Negative codes: patterns are applied to the lowercased text line by line (a different traversal from the
first route, which searches the whole text at once); patterns that could span a line break are also tried
on the text with line breaks replaced by spaces. Positive codes: reuses verify/check_spans.py (written
separately for the span-existence check) on the final evidence span.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
import check_spans  # noqa: E402

SCORED = [f"I{i}" for i in range(1, 14)]


def any_hit(pats, text):
    low = text.lower()
    joined = re.sub(r"\s*\n\s*", " ", low)
    for p in pats:
        rx = re.compile(p, re.I)
        if any(rx.search(line) for line in low.splitlines()) or rx.search(joined):
            return True
    return False


def main():
    terms = json.loads((ROOT / "data" / "search_terms.json").read_text(encoding="utf-8"))
    first = {(r["doc_id"], r["item"]): r for r in csv.DictReader(open(ROOT / "data" / "mechanical_cells.csv", encoding="utf-8"))}
    final = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "codes_final.csv"))}
    diffs, counts = [], {"pos_confirmed": 0, "pos_unconfirmed": 0, "neg_confirmed": 0, "neg_exception": 0}
    for d in sorted(final):
        raw = (ROOT / "corpus" / "fulltext" / f"{d}.txt").read_text(encoding="utf-8", errors="replace")
        tw = check_spans.words(raw)
        flat = re.sub(r"[^a-z0-9]", "", raw.lower())
        for it in SCORED:
            code = final[d][it]
            if code == "NA":
                continue
            if code == "1":
                ev = first[(d, it)]["detail"]
                parts = [p for p in re.split(r"\.\.\.|\u2026", ev) if len(check_spans.words(p)) >= 2]
                ok = bool(parts) and (all(re.sub(r"[^a-z0-9]", "", p.lower()) in flat for p in parts) or
                                      all(check_spans.in_order_window(check_spans.words(p), tw) for p in parts))
                st = "confirmed" if ok else "unconfirmed"
                counts["pos_" + st] += 1
            else:
                if it == "I11":
                    ok = not (any_hit(terms["I11_format"], raw) and any_hit(terms["I11_size"], raw))
                elif it == "I13":
                    ok = not (any_hit(terms["I13_input"], raw) and any_hit(terms["I13_output"], raw))
                else:
                    ok = not any_hit(terms[it], raw)
                st = "confirmed" if ok else "exception"
                counts["neg_" + st] += 1
            fs = first[(d, it)]["status"].replace("resolved", "exception")
            if st != fs:
                diffs.append((d, it, first[(d, it)]["status"], st))
    summ = json.loads((ROOT / "data" / "mechanical_summary.json").read_text())["totals"]
    print("second route:", counts)
    print("first route: ", {k: summ[k] for k in counts})
    print("cell differences:", len(diffs), diffs[:10])


if __name__ == "__main__":
    main()
