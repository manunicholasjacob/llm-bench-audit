"""Recompute the measured effects of Table S6 from the raw files in evidence/data and compare them with
evidence/hazard_magnitudes.csv and evidence/extra_effects.csv.

    python evidence/table_s2.py

Standard library only. The two rows marked "prose only" in Table S6 (H6) have no raw data and are not recomputed.
"""
import csv
import glob
import json
import re
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

E = Path(__file__).resolve().parent
D = E / "data"
med = st.median
ref = {r["hazard_id"]: float(r["value"]) for r in csv.DictReader(open(E / "hazard_magnitudes.csv", encoding="utf-8"))}
ref.update({r["id"]: float(r["value"]) for r in csv.DictReader(open(E / "extra_effects.csv", encoding="utf-8"))})
bad = 0


def lines(p):
    return [json.loads(x) for x in open(D / p, encoding="utf-8") if x.strip()]


def load(p):
    return json.load(open(D / p, encoding="utf-8"))


def medians(rows, key, val):
    g = defaultdict(list)
    for r in rows:
        g[key(r)].append(r[val])
    return {k: med(v) for k, v in g.items()}


def decode(p):
    return [r for r in lines(p) if r.get("phase") == "decode"]


def cv(x):
    return 100 * st.stdev(x) / st.mean(x)


def chk(name, val, want=None):
    global bad
    want = ref[name] if want is None else want
    ok = abs(abs(val) - abs(want)) <= max(1e-3 * abs(want), 6e-5)
    bad += not ok
    print("ok  " if ok else "DIFF", f"{name:22s} {val:10.4f}  recorded {want:10.4f}")


T, B, G, C = "edge-decode-thread-scaling/", "edge-breakeven-speedup/", "gpu-profiling-reproducibility/data/", "edge-cold-start-tax/results/"

# H1 thread count
q = medians(decode(T + "data/randomized_sweep.jsonl"), lambda r: r["threads"], "tok_s_median")
chk("H1a", 100 * (1 - q[20] / max(q.values())))
f = defaultdict(dict)
for p in glob.glob(str(D / T / "data" / "homo_sweep*.jsonl")):
    for r in decode(p):
        f[r["tag"], r["params_B"]][r["threads"]] = r["tok_s"]
chk("H1d", med(100 * (1 - v[4] / max(v.values())) for v in f.values()))

# H2 run order
for p, big, ids in ((T + "data/order_control.jsonl", "H2a", True), (T + "data/pi_order_control.jsonl", "H2c", False)):
    a = defaultdict(dict)
    for r in decode(p):
        a[r["arm"]][r["threads"]] = r["tok_s_median"]
    d = {t: 100 * abs(a["descending"][t] / a["ascending"][t] - 1) for t in a["ascending"] if t in a["descending"]}
    chk(big, max(d.values()))
    if ids:
        chk("H2_order_med_all", med(d.values()))
        chk("H2_order_med_le12", med(v for t, v in d.items() if t <= 12))
        s = [list(a[k].values())[0] for k in ("ref_start", "ref_middle", "ref_end")]
        chk("H2b", 100 * (1 - min(s) / max(s)))
c = [r["tok_s_median"] for r in decode(T + "data/randomized_sweep.jsonl") if r["threads"] == 18]
chk("H2_rand_t18_min", min(c))
chk("H2_rand_t18_max", max(c))

# H3 spread, H5 thermal gate
g = defaultdict(list)
for r in load(G + "v3_thermal_gated_summaries.json"):
    if not r["gate_timeout"]:
        g[r["model"], r["concurrency"]].append(r)
g3 = [x for x in g.values() if len(x) >= 3]
chk("H3a", med(st.stdev(r["mean_ms"] for r in x) / med(r["std_ms"] / r["n_requests"] ** .5 for r in x) for x in g3))
chk("H3 between-seed CV", med(cv([r["mean_ms"] for r in x]) / 100 for x in g3), 0.2907)
chk("H3 within-run CV", med(med(r["std_ms"] / r["mean_ms"] for r in x) for x in g3), 0.1738)
z = [max(v) / min(v) for v in ([r["throughput_rps"] for r in x] for x in g.values()) if len(v) >= 2]
chk("H5b", med(z))
m = []
for j in ("34_P15_floor_sessions", "36_P15_floor_after_reboot", "37_P15_floor_after_reboot3", "52_P15_floor_day2", "53_P15_floor_day3"):
    m.append(med(r["P_mean_W"] for r in lines(B + f"later_runs/{j}/results/floor_sessions.jsonl")
                 if r["stage"] == "floor" and r["window"] == "pinned_2400"))
chk("H3e", 100 * (max(m) / min(m) - 1))

# H4 tails with and without background jobs
for name, p, want in (("H4c", "x86_ungated_CONTAMINATED", None), ("H4 clean", "x86_ungated_clean", 5.3637)):
    g = defaultdict(list)
    for r in lines(G + f"cpu-arms/{p}.jsonl"):
        g[r["model"], r["concurrency"]].append(r["p95_ms"])
    chk(name, med(cv(v) for v in g.values()), want)

# H5c worst-tenant p99 across repeats
g = defaultdict(list)
for k, r in load("edge-thermal-margin-control/data/all_results2.json").items():
    g[re.sub(r"_r\d+$", "", k)].append(max(t["p99_ms"] for t in r["tenants"].values()))
z = [max(v) / min(v) for v in g.values() if len(v) > 1]
chk("H5c", max(z))
chk("H5c median", med(z), 1.2204)

# H7 governor
x = medians(lines(B + "data/v2/E_governor.jsonl"), lambda r: (r["model"], r["threads"], r["gov"]), "lat_median_ms")
chk("H7a", max(100 * abs(v / x[k[0], k[1], "performance"] - 1) for k, v in x.items() if k[2] != "performance"))
x = medians([r for r in lines(B + "later_runs/76_P15_duty_governor/results/duty_gov.jsonl")
             if r["stage"] == "duty" and r["sampler"] == "jitter"],
            lambda r: (r["arm"], r["model"], r["threads"], r["one_thread_duty"]), "lat_median_ms")
for arm in ("ondemand", "schedutil"):
    z = [100 * (v / x[("pinned",) + k[1:]] - 1) for k, v in x.items() if k[0] == arm]
    chk(f"H7_{arm}_median_pct", med(z))
    chk(f"H7_{arm}_worst_pct", max(z))

# H8 background load
x = medians(decode(T + "revision-2026-12/E1_pi_headroom/pi_headroom.jsonl"), lambda r: r["arm"], "tok_s_median")
chk("H8a", x["C_t4_free"] / x["D_t4_loaded"])
chk("H8a three threads", 100 * (1 - x["B_t3_loaded"] / x["A_t3_free"]), 0.2697)


def rate(name):
    base = "barrier-spin-crossover/data/pi-cortex-a76/default-comparison/"
    return st.mean(e["avg_ts"] for i in "12" for e in load(f"{base}D_{name}_r{i}.json") if e["n_gen"] > 0)


chk("H8c", 100 * (1 - rate("hog2_UNSET") / rate("idle_UNSET")))
chk("H8c_hog_sc0_loss_pct", 100 * (1 - rate("hog2_sc0") / rate("idle_UNSET")))
x = medians([r for r in lines(B + "later_runs/30_P15_slowmode_nosampler/results/slowmode.jsonl") if r["threads"] == 4],
            lambda r: (r["model"], r["arm"]), "lat_median_ms")
chk("H8g", med(100 * (v / x[k[0], "sampler_off"] - 1) for k, v in x.items() if k[1] == "sampler_on"))

# H9 cold start
e = [v for v in load(C + "e1_decomposition.json").values() if "steady" in v]
chk("H9a", med(v["total_wake"]["median"] / v["steady"]["median"] for v in e))
chk("H9b", med(v["first_infer"]["median"] / v["steady"]["median"] for v in e))
chk("H9c", med(v["sess_create_cold"]["median"] / v["sess_create_warmfile"]["median"] for v in e))

# H10 tensor types and bytes in the file labelled IQ4_XS
sec = []
for ln in open(D / "edge-format-tax/data/pi5_canonical_quant.log", encoding="utf-8", errors="replace"):
    t = re.search(r"\[\s*(\d+)/\s*\d+\]\s+(\S+)\s.*?(?:converting to (\S+) ..)?\s*size =\s*[\d.]+ MiB(?:\s*->\s*([\d.]+) MiB)?", ln)
    if t:
        if t[1] == "1":
            sec.append([])
        sec[-1].append((t[2], t[3], float(t[4]) if t[4] else 0.0))
for s in sec:
    blk = [t for t in s if t[0].startswith("blk.") and t[1]]
    n = Counter(t[1] for t in blk)
    if "iq4_xs" in n:
        head = next(t[2] for t in s if t[0] == "output.weight")
        chk("H10c", 100 * head / (head + sum(t[2] for t in blk)))
        chk("H10d", 100 * n["iq4_xs"] / sum(n.values()))
y = {r["model_filename"].split("-")[-1].split(".")[0]: med(r["samples_ts"]) * r["model_size"]
     for r in load("edge-format-tax/data/bench_fp16src_E.json") if r["n_gen"] > 0 and r["n_prompt"] == 0 and r["n_threads"] == 2}
chk("H10f", 100 * (y["Q6_K"] / y["IQ4_XS"] - 1))

# H11 runtime configuration
for s in ("60", "75", "80", "86", "89"):
    x = medians(lines(f"llama-cpp-mmvq-crossover-data/raw/bench_sm{s}.jsonl"),
                lambda r: (r["model"], r["quant"], r["binary"], r["ne11"]), "avg_ts")
    z = [v / x[k[0], k[1], "selected", 8] for k, v in x.items() if k[2] == "force_mmq" and k[3] == 8]
    chk(f"H11a_sm{s}_min", min(z))
    chk(f"H11a_sm{s}_max", max(z))
chk("H11d", max(100 * (v["levels"]["basic"]["steady_ms"] / v["levels"]["all"]["steady_ms"] - 1)
                for v in load(C + "e7b_optlevel.json").values()))

# H12 context length
x = medians([r for r in decode(T + "revision-2026-12/E2_pi_context_depth/pi_depth.jsonl") if r["threads"] == 3],
            lambda r: r["depth"], "tok_s_median")
chk("H12a", 100 * (x[4096] / x[0] - 1))
x = {c["ctx"]: c["pp_ts"] for c in load("edge-llm-memory-wall/results/L4_capacity.json")["models"]["qwen0.5b-q4km"]["curve"]}
chk("H12b", 100 * (x[16384] / x[512] - 1))
print("differences:", bad)
raise SystemExit(bool(bad))
