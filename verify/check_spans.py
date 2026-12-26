"""Check that every positive evidence span exists in the saved full text.

    python verify/check_spans.py

Two tests per span: (a) exact match after removing everything but letters and digits; (b) for two-column
PDFs whose text extraction interleaves lines, every word of the span (3+ characters) appears in order
within a window of 12 times the span's word count. Writes verify/SPAN_CHECK.md.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def words(t):
    return re.findall(r"[a-z0-9]{3,}", t.lower())


def in_order_window(sw, tw, factor=12):
    if not sw:
        return False
    win = factor * len(sw)
    first = sw[0]
    for start, w in enumerate(tw):
        if w != first:
            continue
        j, k = start, 0
        while j < len(tw) and j - start <= win and k < len(sw):
            if tw[j] == sw[k]:
                k += 1
            j += 1
        if k == len(sw):
            return True
    return False


def main():
    ids = [r["doc_id"] for r in csv.DictReader(open(ROOT / "data" / "sample.csv", encoding="utf-8"))]
    n = exact = loose = 0
    missing = []
    for d in ids:
        rec = json.loads((ROOT / "corpus" / "coding" / "pass1" / f"{d}.json").read_text(encoding="utf-8"))
        f = ROOT / "corpus" / "fulltext" / f"{d}.txt"
        raw = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
        flat = re.sub(r"[^a-z0-9]", "", raw.lower())
        tw = words(raw)
        for it, v in rec["items"].items():
            if str(v["code"]) != "1" or not v.get("evidence"):
                continue
            n += 1
            parts = [p for p in re.split(r"\.\.\.|\u2026", v["evidence"]) if len(words(p)) >= 2]
            if all(re.sub(r"[^a-z0-9]", "", p.lower()) in flat for p in parts):
                exact += 1
            elif parts and all(in_order_window(words(p), tw) for p in parts):
                loose += 1
            else:
                missing.append(f"{d} {it}: {v['evidence'][:90]}")
    lines = ["# Evidence span check", "", f"Positive spans: {n}. Exact match: {exact}. "
             f"Words in order within a window (column-interleaved text): {loose}. Not found: {len(missing)}.", ""]
    lines += ["- " + m for m in missing]
    (Path(__file__).parent / "SPAN_CHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[2])
    for m in missing:
        print(" ", m)


if __name__ == "__main__":
    main()
