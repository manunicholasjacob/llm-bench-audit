"""Reproduce the numbers of the paper from the coding records, in one command.

    python check.py

1. Checks every file against SHA256SUMS.
2. Copies the folder to a temporary directory, reruns the analysis there and compares every generated value and table
   with expected/ (the inputs the paper was typeset from).
3. Runs the separate recomputations: headline numbers, overturning counts, miss-rate simulation, Table S6.

The quote check, the search-list check and the wrong-document test read the full texts, which are not redistributed.
Their recorded outcomes (data/mechanical_cells.csv, data/gate_tests.json) are used as they are; README.md says how to
rerun them. Nothing outside the temporary directory is written.
"""
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
bad = 0


def report(ok, text):
    global bad
    bad += not ok
    print(("ok    " if ok else "FAIL  ") + text)


def body(p):
    return [x for x in p.read_text("utf-8").splitlines() if x and not x.startswith("%")]


n = wrong = 0
for line in (ROOT / "SHA256SUMS").read_text("utf-8").splitlines():
    digest, name = line.split("  ", 1)
    data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    n += 1
    if hashlib.sha256(data).hexdigest() != digest:
        wrong += 1
        print("      changed:", name)
report(not wrong, f"{n} files match SHA256SUMS")

with tempfile.TemporaryDirectory() as tmp:
    W = Path(tmp) / "work"
    shutil.copytree(ROOT, W, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    paper = W / "paper"
    paper.mkdir()

    def run(*cmd):
        r = subprocess.run([sys.executable, *cmd], cwd=W, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
        if r.returncode:
            print((r.stdout + r.stderr)[-1500:])
        return r

    for s in ("consolidate", "agreement", "analyze", "second_model_agreement", "miss_simulation", "robustness"):
        report(run(f"analysis/{s}.py").returncode == 0, f"analysis/{s}.py ran")
    report(run("analysis/make_paper_inputs.py", str(paper)).returncode == 0, "analysis/make_paper_inputs.py ran")
    for f in sorted((ROOT / "expected").glob("*.tex")):
        new = paper / "generated" / f.name
        same = new.exists() and body(new) == body(f)
        report(same, f"expected/{f.name}: {len(body(f))} lines reproduced")
    for name in ("codes_final.csv", "sample.csv", "prevalence.csv"):
        a, b = ((d / "data" / name).read_bytes().replace(b"\r\n", b"\n") for d in (ROOT, W))
        report(a == b, f"data/{name} reproduced")
    r = run("verify/recompute.py", str(paper))
    report(r.returncode == 0 and "differences: 0" in r.stdout, "separate recomputation of the headline numbers")
    r = run("verify/fragility_recheck.py")
    report("ALL MATCH" in r.stdout, "separate recomputation of the overturning counts")
    r = run("verify/miss_simulation_check.py")
    report(r.returncode == 0, "separate miss-rate simulation: " + (r.stdout.strip().splitlines() or ["no output"])[-1])
    report(run("rules/make_rules_tables.py").returncode == 0 and body(W / "rules" / "RULES_EVIDENCE.md") == body(ROOT / "rules" / "RULES_EVIDENCE.md"),
           "rules/RULES_EVIDENCE.md reproduced from the entries")
    (W / "gap").mkdir()
    report(run("analysis/rule_gap.py", "gap").returncode == 0
           and (W / "gap" / "gap.json").read_text("utf-8") == (ROOT / "expected" / "gap.json").read_text("utf-8"),
           "comparison with the rules and two-way error simulation reproduced")
    r = run("evidence/table_s2.py")
    report("differences: 0" in r.stdout, f"Table S6: {r.stdout.count('ok  ')} effects recomputed from raw data")
    v = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", (ROOT / "expected" / "numbers.tex").read_text("utf-8")))

print()
print(f"Median document states {v['CompMedian']}% of its applicable conditions (95% interval {v['MedLo']} to {v['MedHi']}%);",
      f"{v['BelowThird']} of {v['Ndocs']} documents state fewer than one third.")
print(f"First pass and second model agree on {v['SmFirstPct']}% of 780 cells (kappa {v['SmFirstK']}).")
print(f"Run order randomized or interleaved: {v['PTwok']} of {v['PTwon']} documents.")
print("PASS" if not bad else f"FAIL: {bad} check(s)")
raise SystemExit(bool(bad))
