"""Prevalence of reported controls, with Wilson intervals, and the figures for the manuscript.

    python analysis/analyze.py [figure_dir]

Inputs: data/sample.csv, data/codes_pass1.csv, data/reconciliation.csv, evidence/hazard_magnitudes.csv
Outputs: data/codes_final.csv, data/prevalence.csv, data/prevalence_by_group.csv, data/results.json,
         <figure_dir>/fig_prevalence.pdf, fig_by_status.pdf, fig_completeness.pdf, fig_magnitude.pdf
"""
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy.stats import fisher_exact  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [f"I{i}" for i in range(1, 16)]
LABEL = {"I1": "Thread count", "I2": "Run order", "I3": "Repetitions", "I4": "Dispersion",
         "I5": "Latency distribution", "I6": "Thermal state", "I7": "Power source or mode",
         "I8": "Frequency or governor", "I9": "Background load", "I10": "Warm-up or cold state",
         "I11": "Quantization format and size", "I12": "Runtime version", "I13": "Prompt and output length",
         "I14": "Device and processor", "I15": "Code or data linked"}
SCORED = ITEMS[:13]  # I14 and I15 are descriptive (CODEBOOK.md)


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def main(figdir):
    figdir = Path(figdir)
    figdir.mkdir(parents=True, exist_ok=True)
    meta = {r["doc_id"]: r for r in csv.DictReader(open(ROOT / "data" / "sample.csv", encoding="utf-8"))}
    codes = {r["doc_id"]: {i: r[i] for i in ITEMS}
             for r in csv.DictReader(open(ROOT / "data" / "codes_pass1.csv", encoding="utf-8"))}
    changes = 0
    for r in csv.DictReader(open(ROOT / "data" / "reconciliation.csv", encoding="utf-8")):
        if r["doc_id"] in codes:
            assert codes[r["doc_id"]][r["item"]] == r["pass1"], r
            if r["final"] != r["pass1"]:
                changes += 1
            codes[r["doc_id"]][r["item"]] = r["final"]
    with open(ROOT / "data" / "codes_final.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id"] + ITEMS)
        for d in sorted(codes):
            w.writerow([d] + [codes[d][i] for i in ITEMS])

    def prev(ids, item):
        vals = [codes[d][item] for d in ids if codes[d][item] != "NA"]
        k, n = sum(v == "1" for v in vals), len(vals)
        p, lo, hi = wilson(k, n)
        return {"k": k, "n": n, "p": p, "lo": lo, "hi": hi}

    ids = sorted(codes)
    overall = {i: prev(ids, i) for i in ITEMS}
    with open(ROOT / "data" / "prevalence.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "label", "k", "n", "pct", "lo95", "hi95"])
        for i in ITEMS:
            o = overall[i]
            w.writerow([i, LABEL[i], o["k"], o["n"], round(100 * o["p"], 1), round(100 * o["lo"], 1),
                        round(100 * o["hi"], 1)])

    groups = {"status": lambda d: meta[d]["status"], "frame": lambda d: meta[d]["stratum"],
              "year": lambda d: str(meta[d]["year"]), "device": lambda d: meta[d]["device_class"],
              "doctype": lambda d: meta[d]["doc_type"]}
    by = {}
    with open(ROOT / "data" / "prevalence_by_group.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["grouping", "group", "n_docs", "item", "k", "n", "pct", "lo95", "hi95"])
        for gname, f in groups.items():
            members = defaultdict(list)
            for d in ids:
                members[f(d)].append(d)
            by[gname] = {}
            for g, m in sorted(members.items()):
                by[gname][g] = {"n_docs": len(m)}
                for i in ITEMS:
                    o = prev(m, i)
                    by[gname][g][i] = o
                    w.writerow([gname, g, len(m), i, o["k"], o["n"], round(100 * o["p"], 1),
                                round(100 * o["lo"], 1), round(100 * o["hi"], 1)])

    # completeness: share of applicable scored items stated, per document
    comp = {}
    for d in ids:
        app = [codes[d][i] for i in SCORED if codes[d][i] != "NA"]
        comp[d] = sum(v == "1" for v in app) / len(app)
    comp_sorted = sorted(comp.values())
    med = comp_sorted[len(comp_sorted) // 2] if len(comp_sorted) % 2 else \
        (comp_sorted[len(comp_sorted) // 2 - 1] + comp_sorted[len(comp_sorted) // 2]) / 2
    n_stated = {d: sum(codes[d][i] == "1" for i in SCORED) for d in ids}

    # peer-reviewed vs preprint, Fisher's exact per item (status grouping)
    fisher = {}
    pr = [d for d in ids if meta[d]["status"] == "peer-reviewed"]
    pp = [d for d in ids if meta[d]["status"] == "preprint"]
    for i in SCORED:
        a, b = prev(pr, i), prev(pp, i)
        _, pval = fisher_exact([[a["k"], a["n"] - a["k"]], [b["k"], b["n"] - b["k"]]])
        fisher[i] = pval

    # documents stating none of I2, I6, I8, I9 (the environment items)
    env = ["I2", "I6", "I8", "I9"]
    none_env = sum(all(codes[d][i] != "1" for i in env) for d in ids)
    both_rep_disp = sum(codes[d]["I3"] == "1" and codes[d]["I4"] == "1" for d in ids)

    # design-weighted overall prevalence: frame weight = frame size x observed yield of
    # eligible, freely readable records up to the rank of the last included document
    frame_size = {}
    for s_, fn in (("P", "frame_P.csv"), ("A", "frame_A.csv"), ("G", "grey_candidates.csv")):
        with open(ROOT / "corpus" / fn, encoding="utf-8") as fh:
            frame_size[s_] = sum(1 for _ in csv.DictReader(fh))
    last = {s_: max(int(meta[d]["rank"]) for d in ids if meta[d]["stratum"] == s_) for s_ in "PAG"}
    nstr = {s_: sum(meta[d]["stratum"] == s_ for d in ids) for s_ in "PAG"}
    Wn = {s_: frame_size[s_] * nstr[s_] / last[s_] for s_ in "PAG"}
    Wt = sum(Wn.values())
    weighted = {}
    for i in ITEMS:
        est, var, ok = 0.0, 0.0, True
        for s_ in "PAG":
            o = prev([d for d in ids if meta[d]["stratum"] == s_], i)
            if o["n"] == 0:
                ok = False
                break
            w_ = Wn[s_] / Wt
            est += w_ * o["p"]
            var += w_ ** 2 * o["p"] * (1 - o["p"]) / o["n"]
        if ok:
            h = 1.959964 * math.sqrt(var)
            weighted[i] = {"p": est, "lo": max(0.0, est - h), "hi": min(1.0, est + h)}
    # minimum detectable difference, peer-reviewed vs preprint, 80% power, two-sided 5%, baseline 30%
    n1, n2 = len(pr), len(pp)
    mdd = (1.959964 + 0.841621) * math.sqrt(0.3 * 0.7 * (1 / n1 + 1 / n2))
    # version actually coded for peer-reviewed documents
    ver = Counter()
    for d in pr:
        v = (meta[d]["fulltext_version"] or "").lower()
        ver["arxiv" if "arxiv" in v else ("venue" if "venue" in v else "other")] += 1
    # frame P vs frame A (the pre-registered grouping)
    fisher_frame = {}
    fP = [d for d in ids if meta[d]["stratum"] == "P"]
    fA = [d for d in ids if meta[d]["stratum"] == "A"]
    for i in SCORED + ["I15"]:
        a, b = prev(fP, i), prev(fA, i)
        fisher_frame[i] = fisher_exact([[a["k"], a["n"] - a["k"]], [b["k"], b["n"] - b["k"]]])[1]
    y26 = [d for d in ids if str(meta[d]["year"]) == "2026"]
    yold = [d for d in ids if str(meta[d]["year"]) != "2026"]
    a, b = prev(y26, "I3"), prev(yold, "I3")
    fisher_year_I3 = fisher_exact([[a["k"], a["n"] - a["k"]], [b["k"], b["n"] - b["k"]]])[1]
    a, b = prev(pr, "I15"), prev(pp, "I15")
    fisher_I15 = fisher_exact([[a["k"], a["n"] - a["k"]], [b["k"], b["n"] - b["k"]]])[1]

    res = {
        "weighted": weighted, "frame_weights": Wn, "frame_size": frame_size, "mdd_pr_vs_pp": mdd,
        "peer_version_counts": dict(ver), "fisher_frame_P_vs_A": fisher_frame, "fisher_year_I3": fisher_year_I3,
        "year_I3": {"2026": [a_ := prev(y26, "I3")["k"], prev(y26, "I3")["n"]], "older": [prev(yold, "I3")["k"], prev(yold, "I3")["n"]]},
        "fisher_I15_pr_vs_pp": fisher_I15,
        "n_docs": len(ids), "reconciliation_changes": changes,
        "status_counts": dict(Counter(meta[d]["status"] for d in ids)),
        "year_counts": dict(Counter(str(meta[d]["year"]) for d in ids)),
        "device_counts": dict(Counter(meta[d]["device_class"] for d in ids)),
        "doc_type_counts": dict(Counter(meta[d]["doc_type"] for d in ids)),
        "overall": overall, "by": by,
        "completeness_median": med, "completeness_min": comp_sorted[0], "completeness_max": comp_sorted[-1],
        "docs_with_zero_scored_items": sum(v == 0 for v in n_stated.values()),
        "docs_with_ge_half": sum(v >= 0.5 for v in comp.values()),
        "fisher_pr_vs_pp": fisher, "none_of_env_items": none_env, "rep_and_disp": both_rep_disp,
    }
    (ROOT / "data" / "results.json").write_text(json.dumps(res, indent=1))

    # ---------- figures ----------
    plt.rcParams.update({"font.size": 8, "font.family": "serif", "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42})
    ink, accent, muted = "#222222", "#2b6cb0", "#9aa5b1"

    order = sorted(ITEMS, key=lambda i: overall[i]["p"])
    fig, ax = plt.subplots(figsize=(3.5, 3.4))
    for y, i in enumerate(order):
        o = overall[i]
        col = muted if i in ("I14", "I15") else accent
        ax.plot([100 * o["lo"], 100 * o["hi"]], [y, y], color=col, lw=1.6, solid_capstyle="butt")
        ax.plot(100 * o["p"], y, "o", color=ink, ms=3.5)
        ax.text(101, y, f"{o['k']}/{o['n']}", va="center", fontsize=6.5, color=ink)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([LABEL[i] for i in order])
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Documents stating the condition (%)")
    fig.tight_layout()
    fig.savefig(figdir / "fig_prevalence.pdf", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)

    sts = ["peer-reviewed", "preprint", "grey"]
    cols = {"peer-reviewed": "#2b6cb0", "preprint": "#c05621", "grey": "#4a5568"}
    fig, ax = plt.subplots(figsize=(3.5, 3.6))
    items_sc = sorted(SCORED, key=lambda i: overall[i]["p"])
    for y, i in enumerate(items_sc):
        for k, s in enumerate(sts):
            o = by["status"][s][i]
            if o["n"] == 0:
                continue
            yy = y + (k - 1) * 0.25
            ax.plot([100 * o["lo"], 100 * o["hi"]], [yy, yy], color=cols[s], lw=1.0, alpha=0.8)
            ax.plot(100 * o["p"], yy, "o", color=cols[s], ms=2.8,
                    label=f"{s} (n={by['status'][s]['n_docs']})" if y == 0 else None)
    ax.set_yticks(range(len(items_sc)))
    ax.set_yticklabels([LABEL[i] for i in items_sc])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Documents stating the condition (%)")
    ax.legend(loc="lower right", fontsize=6.5, frameon=False)
    fig.tight_layout()
    fig.savefig(figdir / "fig_by_status.pdf")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(3.5, 1.9))
    vals = [n_stated[d] for d in ids]
    ax.hist(vals, bins=[x - 0.5 for x in range(0, 15)], color=accent, edgecolor="white")
    ax.set_xlabel("Scored conditions stated (of 13)")
    ax.set_ylabel("Documents")
    ax.set_xticks(range(0, 14))
    fig.tight_layout()
    fig.savefig(figdir / "fig_completeness.pdf")
    plt.close(fig)
    print(json.dumps({k: res[k] for k in ("n_docs", "reconciliation_changes", "status_counts", "year_counts",
                                           "completeness_median", "docs_with_zero_scored_items",
                                           "none_of_env_items", "rep_and_disp")}, indent=1))
    for i in ITEMS:
        o = overall[i]
        print(i, LABEL[i], f"{o['k']}/{o['n']}", f"{100*o['p']:.0f}% [{100*o['lo']:.0f}, {100*o['hi']:.0f}]",
              f"fisher p={fisher.get(i, float('nan')):.3f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "figures")
