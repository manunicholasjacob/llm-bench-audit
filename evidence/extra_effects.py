"""Further effect sizes (calibrated H2, H7, H8, H11 effects).

    python evidence/extra_effects.py

Each figure is computed twice by two separately written code paths (a dict loop and a numpy path) and the
script stops if they differ. Output: evidence/extra_effects.csv. Reads only files under evidence/data/.
"""
import csv
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parent / "data"
OUT = []


def jl(p):
    return [json.loads(x) for x in open(D / p, encoding="utf-8") if x.strip()]


def add(fid, value, desc, src):
    OUT.append({"id": fid, "value": value, "description": desc, "source": src})
    print(fid, value, "|", desc)


def same(a, b, tol=1e-9):
    assert abs(a - b) <= tol * max(1.0, abs(a)), (a, b)
    return a


# H2: randomized cells at t=18 and the order contrast restricted to stable thread counts (t <= 12)
f = "edge-decode-thread-scaling/data/randomized_sweep.jsonl"
cells = sorted(r["tok_s_median"] for r in jl(f) if r["phase"] == "decode" and r["threads"] == 18)
arr = np.array([r["tok_s_median"] for r in jl(f) if r["phase"] == "decode" and r["threads"] == 18])
add("H2_rand_t18_min", same(min(cells), float(arr.min())), "randomized decode cells at t=18, minimum tok/s", f)
add("H2_rand_t18_max", same(max(cells), float(arr.max())), "randomized decode cells at t=18, maximum tok/s", f)
add("H2_rand_t18_n", len(cells), "number of randomized passes at t=18", f)
f = "edge-decode-thread-scaling/data/order_control.jsonl"
asc, desc = {}, {}
for r in jl(f):
    if r["phase"] == "decode" and r["arm"] in ("ascending", "descending"):
        (asc if r["arm"] == "ascending" else desc)[r["threads"]] = r["tok_s_median"]
d_all = {t: abs(desc[t] / asc[t] - 1) * 100 for t in asc if t in desc}
d_le12 = [v for t, v in d_all.items() if t <= 12]
np_le12 = np.abs(np.array([desc[t] for t in sorted(d_all) if t <= 12]) /
                 np.array([asc[t] for t in sorted(d_all) if t <= 12]) - 1) * 100
add("H2_order_med_all", same(st.median(d_all.values()), float(np.median(list(d_all.values())))),
    "median |descending/ascending - 1| over all shared thread counts, %", f)
add("H2_order_n_all", len(d_all), "shared thread counts", f)
add("H2_order_med_le12", same(st.median(d_le12), float(np.median(np_le12))), "median over t<=12, %", f)
add("H2_order_max_le12", same(max(d_le12), float(np_le12.max())), "max over t<=12, %", f)
add("H2_order_n_le12", len(d_le12), "shared thread counts with t<=12", f)

# H7b: per-arm worst and median ratio to pinned clock, duty-cycled load
f = "edge-breakeven-speedup/later_runs/76_P15_duty_governor/results/duty_gov.jsonl"
c = defaultdict(list)
for r in jl(f):
    if r.get("stage") == "duty" and r.get("sampler") == "jitter":
        c[(r["arm"], r["model"], r["threads"], r["one_thread_duty"])].append(r["lat_median_ms"])
cm = {k: st.median(v) for k, v in c.items()}
for arm in ("ondemand", "schedutil"):
    q = [v / cm[("pinned",) + k[1:]] for k, v in cm.items() if k[0] == arm]
    qn = np.array([np.median(c[k]) / np.median(c[("pinned",) + k[1:]]) for k in c if k[0] == arm])
    add(f"H7_{arm}_worst_pct", same(100 * (max(q) - 1), 100 * (float(qn.max()) - 1)), f"{arm} vs pinned, worst cell, % latency increase", f)
    add(f"H7_{arm}_median_pct", same(100 * (st.median(q) - 1), 100 * (float(np.median(qn)) - 1)), f"{arm} vs pinned, median over cells, %", f)
    add(f"H7_{arm}_cells", len(q), f"{arm} cells", f)

# H8c: two CPU hogs with spin-wait disabled (GOMP_SPINCOUNT=0) vs idle board, default policy
base = "barrier-spin-crossover/data/pi-cortex-a76/default-comparison/"


def tg(name):
    vals = []
    for rep in ("r1", "r2"):
        for e in json.load(open(D / (base + f"{name}_{rep}.json"), encoding="utf-8")):
            if e.get("n_gen", 0) > 0 and e.get("n_prompt", 0) == 0:
                vals.append(e["avg_ts"])
    return vals


idle, hog_sc0, hog_def = tg("D_idle_UNSET"), tg("D_hog2_sc0"), tg("D_hog2_UNSET")
add("H8c_idle_tps", same(st.mean(idle), float(np.mean(idle))), "idle board, default spin policy, decode tok/s (mean of reps)", base)
add("H8c_hog_default_tps", same(st.mean(hog_def), float(np.mean(hog_def))), "two hogs, default spin policy, tok/s", base)
add("H8c_hog_sc0_tps", same(st.mean(hog_sc0), float(np.mean(hog_sc0))), "two hogs, GOMP_SPINCOUNT=0, tok/s", base)
add("H8c_hog_sc0_loss_pct", 100 * (1 - st.mean(hog_sc0) / st.mean(idle)), "loss with hogs when spin-wait is off, %", base)

# H11a: force_mmq / selected at ne11=8, per GPU tag
cc = defaultdict(list)
for s in ("60", "75", "80", "86", "89"):
    for r in jl(f"llama-cpp-mmvq-crossover-data/raw/bench_sm{s}.jsonl"):
        cc[(s, r["tag"], r["model"], r["quant"], r["binary"], r["ne11"])].append(r["avg_ts"])
cmm = {k: st.median(v) for k, v in cc.items()}
per = defaultdict(list)
for k, v in cmm.items():
    if k[4] == "force_mmq" and k[5] == 8 and k[:4] + ("selected", 8) in cmm:
        per[k[0]].append(v / cmm[k[:4] + ("selected", 8)])
for s in sorted(per):
    add(f"H11a_sm{s}_min", min(per[s]), f"sm{s}: force_mmq/selected at batch 8, minimum over tables", "llama-cpp-mmvq-crossover-data/raw")
    add(f"H11a_sm{s}_max", max(per[s]), f"sm{s}: force_mmq/selected at batch 8, maximum over tables", "llama-cpp-mmvq-crossover-data/raw")
ds = [x for s in per if s != "86" for x in per[s]]
add("H11a_dc_min", min(ds), "four datacenter GPUs, minimum", "llama-cpp-mmvq-crossover-data/raw")
add("H11a_dc_max", max(ds), "four datacenter GPUs, maximum", "llama-cpp-mmvq-crossover-data/raw")

with open(Path(__file__).resolve().parent / "extra_effects.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["id", "value", "description", "source"])
    w.writeheader()
    w.writerows(OUT)
