"""Separate recomputation of every number the abstract, highlights and results text rest on (26 Dec 2026).

    python verify/recompute.py <paper_dir>

Starts from the raw coding records (corpus/coding) and data/reconciliation.csv, imports nothing from analysis/, and
compares with the macros in <paper_dir>/generated/numbers.tex.
"""
import csv
import glob
import json
import math
import random
import re
import statistics as st
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

R = Path(__file__).resolve().parents[1]
mac = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", (Path(sys.argv[1]) / "generated/numbers.tex").read_text("utf-8")))
rd = lambda p: json.loads(Path(p).read_text("utf-8"))
I = [f"I{k}" for k in range(1, 14)]
recs = [rd(f) for f in glob.glob(str(R / "corpus/coding/pass1/*.json"))]
docs = []
for s, q in (("P", 30), ("A", 20), ("G", 10)):
    docs += sorted((d for d in recs if d["stratum"] == s and d["eligible"]), key=lambda d: d["rank"])[:q]
first = {d["doc_id"]: {i: str(d["items"][i]["code"]) for i in I} for d in docs}
code = {d: dict(v) for d, v in first.items()}
rec = list(csv.DictReader(open(R / "data/reconciliation.csv", encoding="utf-8")))
for r in rec:
    if r["item"] in I:
        assert first[r["doc_id"]][r["item"]] == r["pass1"], r
        code[r["doc_id"]][r["item"]] = r["final"]
sec = {d: {i: str(rd(R / f"corpus/coding/second_model/{d}.json")["items"][i]["code"]) for i in I} for d in code}
bad = 0


def chk(name, val, macro):
    global bad
    ok = str(val) == mac[macro]
    bad += not ok
    print("ok  " if ok else "DIFF", name, val, mac[macro])


share = lambda c: [F(sum(v == "1" for v in c[d].values()), sum(v != "NA" for v in c[d].values())) for d in c]
rnd = lambda x: math.floor(100 * x + F(1, 2))
S = share(code)
chk("median completeness", rnd(st.median(S)), "CompMedian")
chk("second model median", rnd(st.median(share(sec))), "SmMedian")
chk("documents below one third", sum(x < F(1, 3) for x in S), "BelowThird")
either = {d: {i: "1" if sec[d][i] == "1" else code[d][i] for i in I} for d in code}
chk("either-model median", rnd(st.median(share(either))), "SmEither")
for i, m in (("I2", "PTwo"), ("I3", "PThree"), ("I5", "PFive"), ("I8", "PEight"), ("I9", "PNine"), ("I10", "PTen")):
    v = [code[d][i] for d in code]
    chk(i + " stated", v.count("1"), m + "k")
    chk(i + " applicable", 60 - v.count("NA"), m + "n")
chk("scored codes", sum(v != "NA" for d in code for v in code[d].values()), "MechCells")
chk("repetitions, broad reading", sum(either[d]["I3"] == "1" for d in code), "ThreeBroad")


def agree(a, b):
    p = [(a[d][i], b[d][i]) for d in a for i in I]
    n = len(p)
    po = sum(x == y for x, y in p) / n
    pe = sum(Counter(x for x, _ in p)[k] * Counter(y for _, y in p)[k] for k in ("1", "0", "NA")) / n / n
    return f"{100 * po:.1f}", f"{(po - pe) / (1 - pe):.2f}"


a = agree(first, sec)
chk("first pass vs second model, %", a[0], "SmFirstPct")
chk("first pass vs second model, kappa", a[1], "SmFirstK")
prior = {r["doc_id"]: r for r in csv.DictReader(open(R / "data/codes_before_recode.csv", encoding="utf-8"))}
late = [(d, i) for d in code for i in I if code[d][i] != prior[d][i]]
chk("codes changed after the recode", len(late), "SmChanged")
logged = {(r["doc_id"], r["item"]) for r in rec if r["source"].startswith(("second-model recode", "codebook check", "processor rule"))}
assert set(late) <= logged, "a change after the recode has no logged reason"
ch = Counter((r["pass1"], r["final"]) for r in rec if r["item"] in I and r["pass1"] != r["final"])
chk("1 to 0", ch["1", "0"], "CorrOneZero")
chk("0 to 1", ch["0", "1"], "CorrZeroOne")
chk("to NA", sum(v for (_, b), v in ch.items() if b == "NA"), "CorrNA")
chk("NA to 0", ch["NA", "0"], "CorrFromNA")
chk("thread count stated", sum(code[d]["I1"] == "1" for d in code), "POnek")
chk("thread count applicable", sum(code[d]["I1"] != "NA" for d in code), "POnen")


def tail(i, r, t=F(1, 10)):
    v = [code[d][i] for d in code if code[d][i] != "NA"]
    need, z = math.ceil(t * len(v)) - v.count("1"), v.count("0")
    return sum(math.comb(z, x) * r ** x * (1 - r) ** (z - x) for x in range(max(need, 0), z + 1))


chk("run order fails at 5%", int(100 * tail("I2", .05) + .5), "SimTwoFive")
chk("run order fails at 10%", int(100 * tail("I2", .10) + .5), "SimTwoTen")
chk("governor fails at 5%", int(100 * tail("I8", .05) + .5), "SimEightFive")
chk("latency fails at 5%", int(100 * tail("I5", .05) + .5), "SimFiveFive")
amb = {(r["doc_id"], r["item"]): r for r in csv.DictReader(open(R / "data/ambiguous_cells.csv", encoding="utf-8"))}
alt = {d: {i: amb[d, i]["other_reading"] if (d, i) in amb and code[d][i] == "1" else code[d][i] for i in I} for d in code}
chk("median with the open codes of 1 read as 0", f"{float(100 * st.median(share(alt))):.1f}", "AmbMedian")
chk("open codes of 1", sum(code[d][i] == "1" for d, i in amb), "AmbOnes")
g = random.Random(99)
for r in (.10, .15):
    h = 0
    for _ in range(20000):
        sh = sorted(sum(v == "1" or (v == "0" and g.random() < r) for v in code[d].values()) /
                    sum(v != "NA" for v in code[d].values()) for d in code)
        h += (sh[29] + sh[30]) / 2 >= 1 / 3 - 1e-12
    print("     median fails at", r, h / 20000, "| paper macro at 15%:", mac["SimMedFifteen"])
print("differences:", bad)
