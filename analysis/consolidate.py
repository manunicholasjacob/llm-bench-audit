"""Collect pass-1 records, apply the quotas in rank order, and draw the pass-2 sample.

    python analysis/consolidate.py

Writes:
  data/fulltext_outcomes.csv  every document examined at full text, with eligibility and reason
  data/sample.csv             the 60 included documents (first eligible per frame, in rank order)
  data/codes_pass1.csv        one row per included document, items I1..I15
  data/pass2_sample.csv       the 20% re-coding sample (seed 20261224), drawn from data/sample.csv
"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
QUOTA = {"P": 30, "A": 20, "G": 10}
ITEMS = [f"I{i}" for i in range(1, 16)]
# Publication status at 23 Dec 2026 when it differs from the sampling frame (from the arXiv comments
# field, recorded by the coder; see PROTOCOL.md Deviations).
STATUS_OVERRIDE = {"A_0083": "peer-reviewed", "A_0089": "peer-reviewed"}


def load(pass_name):
    recs = {}
    for f in sorted((ROOT / "corpus" / "coding" / pass_name).glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        recs[d["doc_id"]] = d
    return recs


def main():
    recs = load("pass1")
    (ROOT / "data").mkdir(exist_ok=True)
    with open(ROOT / "data" / "fulltext_outcomes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id", "stratum", "rank", "eligible", "exclusion_reason", "fulltext_version"])
        for d in sorted(recs.values(), key=lambda d: (d["stratum"], d["rank"])):
            w.writerow([d["doc_id"], d["stratum"], d["rank"], d["eligible"],
                        d.get("exclusion_reason", ""), d.get("fulltext_version", "")])
    sample = []
    for s, q in QUOTA.items():
        elig = sorted((d for d in recs.values() if d["stratum"] == s and d["eligible"]),
                      key=lambda d: d["rank"])
        if len(elig) < q:
            raise SystemExit(f"stratum {s}: only {len(elig)} eligible, quota {q}")
        sample += elig[:q]
        print(s, "eligible coded:", len(elig), "included:", q, "last included rank:", elig[q - 1]["rank"])
    fields = ["doc_id", "stratum", "status", "rank", "year", "title", "venue_or_source", "fulltext_url",
              "fulltext_version", "device_class", "accelerator", "runtimes", "doc_type", "n_devices"]
    status_of = {"P": "peer-reviewed", "A": "preprint", "G": "grey"}
    with open(ROOT / "data" / "sample.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for d in sample:
            row = dict(d)
            row["status"] = STATUS_OVERRIDE.get(d["doc_id"], status_of[d["stratum"]])
            w.writerow(row)
    with open(ROOT / "data" / "codes_pass1.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id"] + ITEMS)
        for d in sample:
            w.writerow([d["doc_id"]] + [d["items"][i]["code"] for i in ITEMS])
    rng = np.random.default_rng(20261224)
    ids = sorted(d["doc_id"] for d in sample)
    pick = sorted(rng.choice(ids, size=12, replace=False).tolist())
    with open(ROOT / "data" / "pass2_sample.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id"])
        w.writerows([[p] for p in pick])
    print("pass-2 sample:", pick)


if __name__ == "__main__":
    main()
