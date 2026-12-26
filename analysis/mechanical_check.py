"""Mechanical check of every scored code (I1 to I13), the confirmed-subset analysis, and sensitivity bounds.

    python analysis/mechanical_check.py

A "stated" (1) code is confirmed when its verbatim evidence span is found in the saved full text: exact match
after keeping only letters and digits, or, for text extracted from two-column PDFs, every word of the span
(3+ characters) in order within a window of 12 times its word count.
A "not stated" (0) code is confirmed when none of the published patterns in data/search_terms.json matches
the saved full text (for I11 and I13, when either required part has no match). A 0 with a match is an
exception: the pattern found a candidate statement that the coding judged not to qualify. NA codes are not
checked. Outputs: data/mechanical_cells.csv, data/mechanical_summary.json, data/sensitivity.json.
"""
import csv
import json
import math
import re
from pathlib import Path

from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[1]
SCORED = [f"I{i}" for i in range(1, 14)]
ENV = ["I2", "I6", "I8", "I9"]


def words(t):
    return re.findall(r"[a-z0-9]{3,}", t.lower())


def in_order(sw, tw, factor=12):
    if not sw:
        return False
    win = factor * len(sw)
    for start, w in enumerate(tw):
        if w != sw[0]:
            continue
        j, k = start, 0
        while j < len(tw) and j - start <= win and k < len(sw):
            if tw[j] == sw[k]:
                k += 1
            j += 1
        if k == len(sw):
            return True
    return False


def span_found(ev, raw, flat, tw):
    parts = [p for p in re.split(r"\.\.\.|\u2026|\[\.\.\.\]", ev) if len(words(p)) >= 2]
    if not parts:
        return False
    if all(re.sub(r"[^a-z0-9]", "", p.lower()) in flat for p in parts):
        return True
    return all(in_order(words(p), tw) for p in parts)


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def main():
    terms = json.loads((ROOT / "data" / "search_terms.json").read_text(encoding="utf-8"))
    comp = {k: [re.compile(p, re.I) for p in v] for k, v in terms.items() if not k.startswith("_")}
    final = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "codes_final.csv"))}
    meta = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "sample.csv", encoding="utf-8"))}
    over = {(r["doc_id"], r["item"]): r["evidence"]
            for r in csv.DictReader(open(ROOT / "data" / "evidence_overrides.csv", encoding="utf-8"))}
    p2ids = {r["doc_id"] for r in csv.DictReader(open(ROOT / "data" / "pass2_sample.csv"))}
    exc_path = ROOT / "data" / "exception_cells.csv"
    resolved = {(r["doc_id"], r["item"]) for r in csv.DictReader(open(exc_path, encoding="utf-8"))
                if r["verdict"] == "stays_0"} if exc_path.exists() else set()
    cells = []
    for d in sorted(final):
        raw = (ROOT / "corpus" / "fulltext" / f"{d}.txt").read_text(encoding="utf-8", errors="replace")
        flat = re.sub(r"[^a-z0-9]", "", raw.lower())
        tw = words(raw)
        p1 = json.loads((ROOT / "corpus" / "coding" / "pass1" / f"{d}.json").read_text(encoding="utf-8"))
        p2 = json.loads((ROOT / "corpus" / "coding" / "pass2" / f"{d}.json").read_text(encoding="utf-8")) \
            if d in p2ids else None
        for it in SCORED:
            code = final[d][it]
            row = {"doc_id": d, "item": it, "code": code, "status": "", "detail": ""}
            if code == "NA":
                row["status"] = "na"
            elif code == "1":
                ev = ""
                if str(p1["items"][it]["code"]) == "1":
                    ev = p1["items"][it].get("evidence", "")
                elif p2 and str(p2["items"][it]["code"]) == "1":
                    ev = p2["items"][it].get("evidence", "")
                ev = over.get((d, it), ev)
                ok = span_found(ev, raw, flat, tw)
                row["status"] = "confirmed" if ok else "unconfirmed"
                row["detail"] = ev[:160]
            else:
                keys = [it] if it in comp else [it + "_format", it + "_size"] if it == "I11" else \
                    [it + "_input", it + "_output"]
                hits = {}
                for k in keys:
                    for rx in comp[k]:
                        m = rx.search(raw)
                        if m:
                            hits[k] = raw[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")
                            break
                if len(keys) == 1:
                    ok = not hits
                else:
                    ok = len(hits) < len(keys)  # a required part is absent
                row["status"] = "confirmed" if ok else ("resolved" if (d, it) in resolved else "exception")
                row["detail"] = " | ".join(f"{k}: {v}" for k, v in hits.items())[:300]
            cells.append(row)
    with open(ROOT / "data" / "mechanical_cells.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(cells[0]))
        w.writeheader()
        w.writerows(cells)

    by = {}
    for it in SCORED:
        c = [x for x in cells if x["item"] == it]
        s1c = sum(x["code"] == "1" and x["status"] == "confirmed" for x in c)
        s1u = sum(x["code"] == "1" and x["status"] == "unconfirmed" for x in c)
        s0c = sum(x["code"] == "0" and x["status"] == "confirmed" for x in c)
        s0e = sum(x["code"] == "0" and x["status"] in ("exception", "resolved") for x in c)
        s0r = sum(x["code"] == "0" and x["status"] == "resolved" for x in c)
        n = s1c + s1u + s0c + s0e
        pc, plo, phi = wilson(s1c, s1c + s0c)
        by[it] = {"n": n, "pos_confirmed": s1c, "pos_unconfirmed": s1u, "neg_confirmed": s0c,
                  "neg_exception": s0e, "neg_resolved": s0r, "na": sum(x["code"] == "NA" for x in c),
                  "prev_all": (s1c + s1u) / n, "prev_confirmed_subset": pc, "ci_confirmed": [plo, phi],
                  "n_confirmed_subset": s1c + s0c,
                  "lower_bound": s1c / n, "upper_bound": (s1c + s1u + s0e) / n}
    tot = {k: sum(by[i][k] for i in SCORED) for k in ("pos_confirmed", "pos_unconfirmed", "neg_confirmed",
                                                         "neg_exception", "neg_resolved", "na")}
    tot["scored_cells"] = tot["pos_confirmed"] + tot["pos_unconfirmed"] + tot["neg_confirmed"] + tot["neg_exception"]
    tot["confirmed"] = tot["pos_confirmed"] + tot["neg_confirmed"]

    # completeness on the confirmed subset (per document, confirmed cells only)
    def doc_comp(d, mode):
        vals = []
        for it in SCORED:
            x = next(c for c in cells if c["doc_id"] == d and c["item"] == it)
            if x["code"] == "NA":
                continue
            if mode == "confirmed" and x["status"] not in ("confirmed",):
                continue
            if mode == "upper":
                vals.append(1 if (x["code"] == "1" or x["status"] in ("exception", "resolved")) else 0)
            else:
                vals.append(1 if x["code"] == "1" else 0)
        return sum(vals) / len(vals) if vals else None

    def median(v):
        v = sorted(x for x in v if x is not None)
        n = len(v)
        return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2

    comp_all = median([doc_comp(d, "all") for d in final])
    comp_conf = median([doc_comp(d, "confirmed") for d in final])
    comp_upper = median([doc_comp(d, "upper") for d in final])
    noenv_conf = sum(all(not (x["code"] == "1") for x in cells if x["doc_id"] == d and x["item"] in ENV
                         and x["status"] == "confirmed") and
                     all(x["status"] == "confirmed" for x in cells if x["doc_id"] == d and x["item"] in ENV
                         and x["code"] != "NA") for d in final)

    # peer-reviewed vs preprint on the confirmed subset
    fisher_conf = {}
    for it in SCORED:
        g = {}
        for grp in ("peer-reviewed", "preprint"):
            c = [x for x in cells if x["item"] == it and meta[x["doc_id"]]["status"] == grp and x["status"] == "confirmed"]
            g[grp] = (sum(x["code"] == "1" for x in c), len(c))
        a, b = g["peer-reviewed"], g["preprint"]
        fisher_conf[it] = fisher_exact([[a[0], a[1] - a[0]], [b[0], b[1] - b[0]]])[1] if a[1] and b[1] else None

    summ = {"totals": tot, "by_item": by, "completeness_median_all": comp_all,
            "completeness_median_confirmed": comp_conf, "completeness_median_upper": comp_upper,
            "docs_all_env_confirmed_zero": noenv_conf,
            "fisher_confirmed_min": min(v for v in fisher_conf.values() if v is not None)}
    (ROOT / "data" / "mechanical_summary.json").write_text(json.dumps(summ, indent=1))

    # ---- sensitivity bounds: how many codes must be wrong before each conclusion changes ----
    sens = {}
    # C1: each environment item (I2, I8, I9) stated by fewer than one in ten applicable documents
    for it in ("I2", "I8", "I9", "I5"):
        b = by[it]
        k = b["pos_confirmed"] + b["pos_unconfirmed"]
        need = math.ceil(0.10 * b["n"]) - k  # 0 -> 1 flips to reach 10%
        sens[f"{it}_below_10pct"] = {"stated": k, "n": b["n"], "flips_needed": need,
                                     "exceptions_available": b["neg_exception"],
                                     "flips_as_share_of_zeros": need / (b["n"] - k)}
    # C2: median completeness below one third (the median document's share of stated conditions)
    docs = sorted(final)
    per = []
    for d in docs:
        app = [final[d][it] for it in SCORED if final[d][it] != "NA"]
        per.append((sum(v == "1" for v in app), len(app)))
    target = 1 / 3
    # minimal flips: raise documents at or above the median position first, cheapest first
    need_docs = sorted(max(0, math.ceil(target * n - k)) for k, n in per)
    half = len(per) // 2 + 1
    flips_median = sum(need_docs[:half])
    sens["median_completeness_reaches_one_third"] = {"current_median": comp_all, "flips_needed": flips_median,
                                                     "share_of_zero_cells": flips_median /
                                                     sum(n - k for k, n in per)}
    # C3: no detectable peer-reviewed vs preprint difference: flips in one group to reach p < 0.05
    c3 = {}
    for it in SCORED:
        g = {}
        for grp in ("peer-reviewed", "preprint"):
            v = [final[d][it] for d in docs if meta[d]["status"] == grp and final[d][it] != "NA"]
            g[grp] = [sum(x == "1" for x in v), len(v)]
        best = None
        for grp, other in (("peer-reviewed", "preprint"), ("preprint", "peer-reviewed")):
            k, n = g[grp]
            ko, no = g[other]
            for f in range(0, n - k + 1):
                p = fisher_exact([[k + f, n - k - f], [ko, no - ko]])[1]
                if p < 0.05:
                    best = f if best is None else min(best, f)
                    break
            for f in range(0, k + 1):
                p = fisher_exact([[k - f, n - k + f], [ko, no - ko]])[1]
                if p < 0.05:
                    best = f if best is None else min(best, f)
                    break
        c3[it] = best
    sens["peer_vs_preprint_flips_to_p05"] = c3
    sens["peer_vs_preprint_min_flips"] = min(v for v in c3.values() if v is not None)
    (ROOT / "data" / "sensitivity.json").write_text(json.dumps(sens, indent=1))
    print(json.dumps(tot, indent=1))
    for it in SCORED:
        b = by[it]
        print(it, f"1:{b['pos_confirmed']}+{b['pos_unconfirmed']}u 0:{b['neg_confirmed']}+{b['neg_exception']}e",
              f"all {100*b['prev_all']:.0f}% conf {100*b['prev_confirmed_subset']:.0f}% (n={b['n_confirmed_subset']})",
              f"bounds [{100*b['lower_bound']:.0f}, {100*b['upper_bound']:.0f}]")
    print("completeness median all/confirmed/upper", comp_all, comp_conf, comp_upper)
    print(json.dumps(sens, indent=1))


if __name__ == "__main__":
    main()
