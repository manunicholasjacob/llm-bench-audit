"""Audited reports against the published rules, and simulated coding errors in both directions.

    python analysis/rule_gap.py [out_dir]

Prints the numbers of Sections 4.2 and 4.4. With out_dir, also writes gap.json and gap_numbers.tex there.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REPORTED = [1, 6, 7, 8, 9, 11, 12]  # conditions that at least one rule set requires to be reported (rules/RULES_EVIDENCE.md)
with open(ROOT / "data" / "codes_final.csv", encoding="utf-8") as fh:
    rows = list(csv.DictReader(fh))
A = np.array([[np.nan if r[f"I{i}"] == "NA" else float(r[f"I{i}"]) for i in range(1, 14)] for r in rows])
applies = np.sum(~np.isnan(A), 1)


def median(stated, of):
    return float(np.median(stated / of) * 100)


R = A[:, [i - 1 for i in REPORTED]]
stated, app = np.nansum(R, 1), np.sum(~np.isnan(R), 1)
out = {"documents": len(rows), "median_all": median(np.nansum(A, 1), applies), "median_reported": median(stated, app),
       "mean_stated": float(stated.mean()), "mean_applicable": float(app.mean()),
       "documents_stating_all": int((stated == app).sum()), "documents_stating_none": int((stated == 0).sum())}

# The rules ask for the quantization method or data type, the codebook for the exact format and the model size together.
# data/quantization_named.csv lists what each document coded 0 names; counting that as stated gives the lenient figures.
with open(ROOT / "data" / "quantization_named.csv", encoding="utf-8") as fh:
    named = {r["doc_id"] for r in csv.DictReader(fh)}
assert named == {r["doc_id"] for r in rows if r["I11"] == "0"}
Q = A.copy()
Q[[r["doc_id"] in named for r in rows], 10] = 1
RQ = Q[:, [i - 1 for i in REPORTED]]
stated_q = np.nansum(RQ, 1)
out["any_quantization_label_counts"] = {
    "mean_stated": float(stated_q.mean()), "documents_stating_all": int((stated_q == app).sum()),
    "documents_stating_none": int((stated_q == 0).sum()), "median_all": median(np.nansum(Q, 1), applies),
    "below_one_third": int((np.nansum(Q, 1) / applies < 1 / 3).sum())}
# Documents coded NA for quantization that do not give the precision of their models, and the two weak entries of the list.
ids = [r["doc_id"] for r in rows]
NO_PRECISION = "A_0004 A_0054 P_0042 P_0065 P_0067 P_0073 P_0117 P_0143 P_0229 P_0307 P_0344".split()
assert all(r["I11"] == "NA" for r in rows if r["doc_id"] in NO_PRECISION)
for label, docs in (("no_precision_counted_as_not_stated", NO_PRECISION), ("without_two_weak_entries", ["P_0324", "G_0024"])):
    S = Q.copy()
    S[[i in docs for i in ids], 10] = 0
    S = S[:, [i - 1 for i in REPORTED]]
    a = (~np.isnan(S)).sum(1)
    out["any_quantization_label_counts"][label] = {"mean_stated": float(np.nansum(S, 1).mean()), "mean_applicable": float(a.mean()),
                                                   "documents_stating_none": int((np.nansum(S, 1) == 0).sum())}
# Against each rule set alone (conditions with status R in rules/RULES_EVIDENCE.md), with the same lenient count.
BY_SET = {"MLPerf Mobile": [11, 12], "MLPerf Inference": [6, 11, 12], "MLCommons power": [7, 8],
          "SPEC CPU 2017": [1, 6, 7, 8, 9, 12], "SPECpower_ssj2008": [1, 6, 7, 8, 9, 12]}
assert sorted(set(sum(BY_SET.values(), []))) == REPORTED
out["by_rule_set"] = {}
for name, req in BY_SET.items():
    S = Q[:, [i - 1 for i in req]]
    st, ap = np.nansum(S, 1), (~np.isnan(S)).sum(1)
    out["by_rule_set"][name] = {"mean_stated": float(st.mean()), "mean_applicable": float(ap.mean()),
                                "documents_stating_all": int(((st == ap) & (ap > 0)).sum())}
# SPEC CPU 2017 accepts a nominal clock rate; documents coded 0 whose matched sentence gives one
with open(ROOT / "data" / "exception_sentences.csv", encoding="utf-8-sig") as fh:
    nominal = {r["doc_id"] for r in csv.DictReader(fh) if r["item"] == "I8" and r["decision"] == "SPEC"}
nominal &= {r["doc_id"] for r in rows if r["I8"] == "0"}
S = Q.copy()
S[[i in nominal for i in ids], 7] = 1
out["any_quantization_label_counts"]["with_nominal_clock"] = {"documents": len(nominal),
    "mean_stated": float(np.nansum(S[:, [i - 1 for i in REPORTED]], 1).mean())}
no_order = np.delete(A, 1, axis=1)
out["median_without_run_order"] = median(np.nansum(no_order, 1), np.sum(~np.isnan(no_order), 1))

rng = np.random.default_rng(20270102)


def simulate(r01, r10, rho=0.0, n=20000, A=A):
    """Mean of the median, and percentage of runs in which it reaches one third."""
    if rho and r01:
        k = (1 - rho) / rho
        q = rng.beta(r01 * k, (1 - r01) * k, size=(n, len(A), 1))
    else:
        q = r01
    u = rng.random((n,) + A.shape)
    B = np.where(A == 0, (u < q) * 1.0, np.where(A == 1, (u >= r10) * 1.0, np.nan))
    m = np.median(np.nansum(B, 2) / applies, axis=1) * 100
    return {"codes_of_0_wrong": r01, "codes_of_1_wrong": r10, "icc": rho, "mean_median": float(m.mean()),
            "reaches_one_third_pct": float(np.mean(m >= 100 / 3 - 1e-9) * 100)}


out["simulations"] = [simulate(a, b) for a in (0, .05, .10, .15) for b in (0, .05, .10, .16)]
out["simulations"] += [simulate(a, 0, .3, 10000) for a in (.05, .10)]
out["any_quantization_label_counts"]["simulations"] = [simulate(a, 0, A=Q) for a in (.05, .10, .15)]
print(json.dumps(out, indent=1))
if len(sys.argv) > 1:
    d = Path(sys.argv[1])
    lenient = out["any_quantization_label_counts"]
    assert out["documents_stating_all"] == lenient["documents_stating_all"] == 0
    sim = {(s["codes_of_0_wrong"], s["codes_of_1_wrong"], s["icc"]): s["mean_median"] for s in out["simulations"]}
    assert lenient["documents_stating_none"] == 8 and lenient["with_nominal_clock"]["documents"] == 7
    assert [out["by_rule_set"][n]["documents_stating_all"] for n in ("MLPerf Mobile", "SPEC CPU 2017", "SPECpower_ssj2008")] == [18, 0, 0]
    (d / "gap.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    vals = (("GapNone", out["documents_stating_none"]), ("GapMean", f"{out['mean_stated'] + 1e-9:.1f}"),
            ("GapApp", f"{out['mean_applicable']:.1f}"), ("GapOneOnly", f"{sim[(0, .16, 0.0)]:.0f}"),
            ("GapNominal", f"{lenient['with_nominal_clock']['mean_stated']:.1f}"),
            *[(f"Gap{k}{s}", f"{out['by_rule_set'][n][f]:.1f}") for k, n in (("Mob", "MLPerf Mobile"), ("Inf", "MLPerf Inference"), ("Spec", "SPEC CPU 2017"))
              for s, f in (("S", "mean_stated"), ("A", "mean_applicable"))],
            ("GapMobAll", "Eighteen"), ("GapLenMean", f"{lenient['mean_stated']:.1f}"), ("GapLenNone", "eight"), ("GapLenMedian", f"{lenient['median_all']:.0f}"),
            ("GapLenBelow", lenient["below_one_third"]), ("GapLenFail", f"{lenient['simulations'][1]['reaches_one_third_pct']:.1f}"), ("GapBoth", f"{sim[(.10, .16, 0.0)]:.0f}"))
    (d / "gap_numbers.tex").write_text("% generated by analysis/rule_gap.py\n" + "".join(
        f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in vals), encoding="utf-8", newline="\n")
