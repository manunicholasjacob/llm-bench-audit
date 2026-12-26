"""Put each sampling frame in the seeded random order used for screening (PROTOCOL.md, "Selection").

    python corpus/order.py            # writes corpus/order_P.csv, order_A.csv, order_G.csv
    python corpus/order.py show P 1 50   # print ranks 1..50 of frame P for screening

Frames are sorted by a stable key first, so the order depends only on the frame contents and the seed.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEED = 20261223


def load(name):
    with open(HERE / name, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def key_of(stratum, r):
    if stratum == "G":
        return r["url"]
    return r["openalex_id"] or ("arXiv:" + r["arxiv_id"]) or r["title"]


def write_orders():
    frames = {"P": load("frame_P.csv"), "A": load("frame_A.csv"), "G": load("grey_candidates.csv")}
    for s, rows in frames.items():
        rows = sorted(rows, key=lambda r: key_of(s, r))
        rng = np.random.default_rng(SEED)
        perm = rng.permutation(len(rows))
        with open(HERE / f"order_{s}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["rank", "key", "title", "date", "venue_or_source", "link", "abstract"])
            for rank, i in enumerate(perm, 1):
                r = rows[i]
                if s == "G":
                    w.writerow([rank, key_of(s, r), r["title"], r["date"], r["source"], r["url"], ""])
                else:
                    link = ("https://doi.org/" + r["doi"]) if r["doi"] else (
                        "https://arxiv.org/abs/" + r["arxiv_id"] if r["arxiv_id"] else r["oa_url"])
                    w.writerow([rank, key_of(s, r), r["title"], r["date"], r["venue"], link, r["abstract"]])
        print(s, len(rows))


def show(s, a, b, width=260):
    for r in load(f"order_{s}.csv")[int(a) - 1:int(b)]:
        print(f"[{r['rank']}] {r['title']} | {r['date'][:7]} | {r['venue_or_source'][:40]}")
        if r["abstract"]:
            print("    " + r["abstract"][:width])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "show":
        show(*sys.argv[2:5], *(int(x) for x in sys.argv[5:6]))
    else:
        write_orders()
