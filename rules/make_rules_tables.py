"""Single source for the comparison of the 13 conditions with published rule sets.

    python make_rules_tables.py

Writes tables/tab_rules.tex (main text), tables/tab_rule_passages.tex (supplement),
tables/rules_numbers.tex (counts used in the text) and RULES_EVIDENCE.md.
The entries below were typed in after reading each source on the access date; nothing is computed from
the coded reports. Status: R = must be reported; S = the rules set or bound it; A = advised only;
none = nothing found in the text read; na = the condition has no counterpart in that benchmark;
inf = the power rules apply the MLPerf Inference rules (their section 5).
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "tables"
OUT.mkdir(exist_ok=True)
ACCESS = "2 January 2027"

SETS = ["mob", "inf", "pow", "cpu", "ssj", "itu"]
NAME = {"mob": "MLPerf Mobile", "inf": "MLPerf Inference", "pow": "MLCommons power rules",
        "cpu": "SPEC CPU 2017", "ssj": "SPECpower_ssj2008", "itu": "ITU-T F.748.11"}

# tag -> (set, title, version, URL, how read)
DOCS = {
    "P": ("mob", "MLPerf Mobile Inference Benchmark (Reddi et al., MLSys 2022)", "arXiv copy 2012.02328, read for section numbers",
          "https://arxiv.org/pdf/2012.02328", "full text of the PDF"),
    "M": ("mob", "MLPerf Mobile Inference Rules", "version 4.0, updated 8 May 2025, marked \"not yet final\"; file commit 404e4c28 of 15 Oct 2026",
          "https://github.com/mlcommons/mobile_open/blob/main/rules/mobile_inference_rules.adoc", "full text"),
    "V": ("mob", "MLPerf Mobile v3.0 Submission Process and Auditing Protocols", "file commit 4e704a3d of 1 Mar 2023; headings are not numbered",
          "https://github.com/mlcommons/mobile_open/blob/main/rules/submissionRuleV3_0.adoc", "full text"),
    "I": ("inf", "MLPerf Inference Rules", "file commit ff7edba5 of 20 Aug 2026",
          "https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc", "full text"),
    "B": ("inf", "MLPerf submission rules (Training and Inference)", "file commit 62481c70 of 6 Feb 2026",
          "https://github.com/mlcommons/policies/blob/master/submission_rules.adoc", "full text"),
    "W": ("pow", "MLPerf Inference v2.0 Power Measurement Rules", "updated 5 Jan 2022; file commit d6977ba9 of 26 Jun 2023",
          "https://github.com/mlcommons/inference_policies/blob/master/power_measurement.adoc", "full text"),
    "C": ("cpu", "SPEC CPU 2017 Run and Reporting Rules", "runrules.html revision 6644 of 13 Sep 2021",
          "https://www.spec.org/cpu2017/Docs/runrules.html", "full text"),
    "J": ("ssj", "SPECpower_ssj2008 Run and Reporting Rules", "last updated 18 May 2015",
          "https://www.spec.org/power/docs/specpower_ssj2008-run_reporting_rules/", "full text"),
    "T": ("itu", "Recommendation ITU-T F.748.11, Metrics and evaluation methods for a deep neural network processor benchmark",
          "edition 1.0, approved 13 Aug 2020, in force", "https://www.itu.int/rec/T-REC-F.748.11-202008-I", "full text of the free PDF"),
}

CONDS = ["Thread count", "Run order", "Repetitions", "Dispersion", "Latency distribution", "Thermal state",
         "Power source or mode", "Frequency or governor", "Background load", "Warm-up or cold state",
         "Quantization format and size", "Runtime version", "Prompt and output length"]

# (condition number, rule set) -> list of (status, doc tag, section, short remark for the cell, note)
E = {
 (1, "mob"): [], (1, "inf"): [], (1, "pow"): "inf",
 (1, "cpu"): [("S", "C", "3.7", "", "The tester chooses the number of threads for the SPECspeed runs; one number applies to all base runs of a suite."),
              ("R", "C", "3.4", "", "The run-time environment must be fully described; the first example in the rule counts the number of threads as part of it."),
              ("R", "C", "4.1", "", "Full disclosure includes the configuration file and every choice that differs from the default. The thread count is not named.")],
 (1, "ssj"): [("S", "J", "2.5", "", "The number of scheduler threads is a fixed parameter derived from the available processors."),
              ("R", "J", "2.5.1", "", "The number of warehouses equals the number of logical processors; a reason must be disclosed when it is overridden."),
              ("R", "J", "3.3.4.4", "", "Affinity settings of the Java virtual machine must be reported.")],
 (1, "itu"): [],
 (2, "mob"): [("S", "P", "6.1", "fixed", "The app runs the models in a specific order, accuracy before performance. The order is fixed, not randomized.")],
 (2, "inf"): [], (2, "pow"): "inf",
 (2, "cpu"): [("S", "C", "3.2.1", "fixed", "When base and peak are both run, the tools run base first, then peak, in one continuous invocation (3.2).")],
 (2, "ssj"): [("S", "J", "2.3.2", "fixed", "Calibration, then target loads from 100% down to 10%, then active idle; the sequence must not be changed.")],
 (2, "itu"): [],
 (3, "mob"): [("S", "V", "Number of iterations", "one", "The number of iterations is one. Rules M5.1 also describe a single test run per scenario, and M3.1 sets minimum samples and duration.")],
 (3, "inf"): [("S", "I", "3", "one", "The number of runs required is one for each scenario, with a minimum duration of 600 seconds.")],
 (3, "pow"): [("S", "W", "5.9", "same run", "Power and performance must come from the same run; the Inference rules set the number of runs.")],
 (3, "cpu"): [("S", "C", "1.2.1", "2 or 3", "Each benchmark is run three times and the median is used, or twice and the slower run is used.")],
 (3, "ssj"): [("S", "J", "2.3.2", "calibration", "At least three calibration intervals, of which the last two are averaged. We found no required number of complete runs.")],
 (3, "itu"): [],
 (4, "mob"): [], (4, "inf"): [], (4, "pow"): "inf", (4, "cpu"): [], (4, "ssj"): [], (4, "itu"): [],
 (5, "mob"): [("S", "M", "3.1", "p90 or mean", "Single-stream metric is the 90th percentile latency for the vision, BERT and Stable Diffusion tasks; the optional Llama tests report mean time to first token and mean tokens per second.")],
 (5, "inf"): [("S", "I", "3", "p90, p99 or p99.9", "Single stream uses a 90th percentile estimate; the server and multistream scenarios use the 99th percentile. One edge benchmark uses the 99.9th percentile (4.1.1).")],
 (5, "pow"): "inf", (5, "cpu"): "na", (5, "ssj"): "na", (5, "itu"): [],
 (6, "mob"): [("S", "P", "6.1", "", "Room temperature between 20 and 25 degrees C is required; an air gap is recommended; the app offers a break of 0 to 5 minutes between tests and a 10-minute break between suites is recommended."),
              ("A", "V", "Temperature range", "", "The exact temperature should be recorded.")],
 (6, "inf"): [("R", "B", "5.7", "cooling", "The system description file must state the cooling (for example liquid or air).")],
 (6, "pow"): "inf",
 (6, "cpu"): [("S", "C", "3.9.3", "", "For runs with power measurement, ambient temperature must not fall below 20 degrees C or exceed the documented limit of the system."),
              ("R", "C", "4.8", "user-built", "For user-built systems the notes must describe cooling that allows the measured performance.")],
 (6, "ssj"): [("S", "J", "2.9", "", "Ambient temperature must be 20 degrees C or above."),
              ("R", "J", "3.3.7", "", "The report contains the minimum ambient temperature for each target load.")],
 (6, "itu"): [],
 (7, "mob"): [("S", "P", "6.1", "battery", "The benchmark runs on battery power; a full charge beforehand is recommended to avoid power-saving mode. The submission process also says the device should not be plugged in (V, Smartphone mode).")],
 (7, "inf"): [],
 (7, "pow"): [("S", "W", "5.2", "", "Power is measured at the wall, with no battery in the supply path."),
              ("R", "W", "6.4", "", "The power management settings used must be documented in a file.")],
 (7, "cpu"): [("S", "C", "3.9.2", "", "For runs with power measurement, line voltage is specified and systems designed to run without external power cannot give valid energy metrics."),
              ("R", "C", "4.4.4", "", "Non-default power management settings must be summarized and explained.")],
 (7, "ssj"): [("S", "J", "2.8", "", "Line voltage is specified; systems designed to run without external power, such as notebooks, cannot give valid results."),
              ("R", "J", "3.3.2", "", "Power provisioning must be given as line-powered or battery-powered.")],
 (7, "itu"): [],
 (8, "mob"): [("S", "M", "2.7", "defaults", "Devices should be tested under their default settings; other changes need consultation with the working group, which is why the entry is S. Neither the governor nor the clock is named.")],
 (8, "inf"): [],
 (8, "pow"): [("S", "W", "5.10", "", "Changes in power management behaviour must not involve manual intervention."),
              ("R", "W", "6.4", "", "The power management settings used must be documented; the governor is not named.")],
 (8, "cpu"): [("R", "C", "4.4.2", "", "Nominal and maximum clock rates are reported, and any adjusted frequency must be entered and explained."),
              ("R", "C", "4.4.4", "", "Non-default power management settings must be summarized and explained.")],
 (8, "ssj"): [("R", "J", "3.3.4.3", "", "CPU frequency is a field of the hardware disclosure."),
              ("R", "J", "3.3.4.4", "", "All power management options used must be reported.")],
 (8, "itu"): [],
 (9, "mob"): [], (9, "inf"): [], (9, "pow"): "inf",
 (9, "cpu"): [("R", "C", "3.3", "", "The system state must be disclosed, and whether any services or daemons are shut down."),
              ("R", "C", "4.5", "", "Shutting down performance-relevant services must be documented in the notes.")],
 (9, "ssj"): [("R", "J", "3.3.4.5", "", "The notes on the system under test must document background load, if any. Most operating system services should stay enabled (2.11.3).")],
 (9, "itu"): [],
 (10, "mob"): [],
 (10, "inf"): [("S", "I", "9.7", "one benchmark", "For the end-to-end retrieval benchmark, loading of the embedding model, the reranker and the language model is not timed. We found no such statement for the other benchmarks.")],
 (10, "pow"): "inf",
 (10, "cpu"): [("S", "C", "3.2.2", "untimed runs", "Two smaller workloads run untimed before the timed one. The rule does not call them a warm-up.")],
 (10, "ssj"): [("S", "J", "2.5.2", "", "The first calibration interval is a warm-up phase that does not affect the load levels.")],
 (10, "itu"): [],
 (11, "mob"): [("R", "M", "8.1", "format", "The quantization method must be described publicly in enough detail to reproduce it; a write-up is part of the submission (9.5). No rule on model size in bytes was found.")],
 (11, "inf"): [("R", "I", "8.1", "", "The quantization method must be described publicly in enough detail to reproduce it."),
               ("R", "B", "5.8", "format", "The data types of weights and inputs must be stated. No rule on model size in bytes was found.")],
 (11, "pow"): "inf", (11, "cpu"): "na", (11, "ssj"): "na", (11, "itu"): [],
 (12, "mob"): [("R", "M", "9.10", "", "Every software component needed to reproduce the result must be identified, for example by commit hash, tag, or name and version.")],
 (12, "inf"): [("R", "B", "5.7", "", "The framework and the other software in the stack must be stated; the examples give versions and commits."),
               ("R", "B", "5.10", "", "Software needed to reproduce the submission must be uniquely identified, for example by commit hash or version.")],
 (12, "pow"): "inf",
 (12, "cpu"): [("R", "C", "4.4.3", "", "Name and version of the operating system and compilers must be given.")],
 (12, "ssj"): [("R", "J", "3.3.4.4", "", "Operating system, Java virtual machine and firmware versions and options must be reported.")],
 (12, "itu"): [],
 (13, "mob"): [("S", "M", "3.1", "data set", "The data sets for the optional Llama tests are fixed, which fixes the prompts. We found no stated output length.")],
 (13, "inf"): [("S", "I", "4.1.1", "input", "The data sets are fixed, with a maximum sequence length for some of them."),
               ("S", "I", "4.1.3", "output", "Numbers of new tokens are bounded for most of the language models, and 9.4 forbids truncating the output.")],
 (13, "pow"): "inf", (13, "cpu"): "na", (13, "ssj"): "na", (13, "itu"): [],
}

# remarks on cells where nothing was found but a reader may expect something
NEAR = [
 (1, "B", "5.7", "The number of cores of the host processor is required, which describes the machine and not the threads used."),
 (2, "I", "4.1.1", "Samples are drawn at random within a run. That concerns the inputs and not the order of the configurations compared."),
 (2, "I", "9.7", "For one retrieval workload the order of the questions is shuffled with a fixed seed. That also concerns the inputs."),
 (4, "I", "3", "Confidence levels and margins of error are used to set the number of queries. They are not statistics to report."),
 (2, "C", "4.1", "The disclosure includes the results page produced by the SPEC tools. A published page that we opened says that results appear in the order in which they were run."),
 (4, "C", "4.1", "The results page produced by the SPEC tools prints the time of every run, as seen on a published page. It gives no statistic of their spread."),
 (4, "M", "2.9", "Results should agree within 5% in five tries, with a wait of five minutes between tries. That is a tolerance; no statistic is reported."),
 (4, "I", "App. A", "An early stopping criterion sets the confidence of the tail latency estimate within one run."),
 (4, "J", "2.5.2", "Limits are set on the spread of calibrated throughput between nodes and on the uncertainty of power samples."),
 (8, "B", "5.7", "Processor and accelerator frequency are fields of the system description, but a response is not required."),
 (9, "V", "Smartphone mode", "Airplane mode, Wi-Fi off and minimum brightness are allowed. They are neither required nor to be reported."),
 (10, "M", "5.1", "The clock starts after the system under test signals that it is ready. This leaves start-up out of the time, but model loading and warm-up are not named."),
 (10, "I", "5.1", "The clock starts after the system under test signals that it is ready. This leaves start-up out of the time, but model loading and warm-up are not named."),
 (10, "T", "8.1.1", "Model loading is left out of the time for training tasks. We found no matching text for inference tasks."),
 (11, "T", "8.2.2", "The format of weights is to be unified for training tasks. We found no matching text for inference tasks."),
 (12, "T", "9.2.2", "The acceleration software provides a detailed description of its engine. A version is not mentioned."),
]


def tex(s):
    return s.replace("%", "\\%").replace("_", "\\_").replace("degrees C", "\\textdegree C").replace(' "', " ``").replace('"', "''")


def sec(tag, s):
    return f"{tag}{s}" if s[0].isdigit() else tag


def cell(v):
    if v == "na":
        return "n/a"
    if v == "inf":
        return "Inf."
    if not v:
        return "none"
    parts = []
    for st in ("S", "R", "A"):
        rows = [r for r in v if r[0] == st]
        if rows:
            secs = ", ".join(sec(r[1], r[2]) for r in rows)
            rem = [r[3] for r in rows if r[3]]
            parts.append(f"\\textbf{{{st}}} {secs}" + (f" ({', '.join(rem)})" if rem else ""))
    return "; ".join(parts)


with open(OUT / "tab_rules.tex", "w", encoding="utf-8", newline="\n") as fh:
    fh.write("% generated by make_rules_tables.py; do not edit\n")
    for n, c in enumerate(CONDS, 1):
        # the ITU-T column is empty for all 13 conditions and is described in the text
        assert E[(n, "itu")] == []
        k = "One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen".split()[n - 1]
        fh.write(f"{n} & {c} & " + " & ".join(cell(E[(n, s)]) or "none" for s in SETS[:-1]) + f" & \\P{k}k/\\P{k}n \\\\\n")

with open(OUT / "tab_rule_passages.tex", "w", encoding="utf-8", newline="\n") as fh:
    fh.write("% generated by make_rules_tables.py; do not edit\n")
    for n, c in enumerate(CONDS, 1):
        first = f"{n} {c}"
        for s in SETS:
            if isinstance(E[(n, s)], str):
                continue
            for st, tag, sc, _, note in E[(n, s)]:
                fh.write(f"{first} & {tag}{' ' if not sc[0].isdigit() else ''}{tex(sc)} & {st} & {tex(note)} \\\\\n")
                first = ""
        for m, tag, sc, note in NEAR:
            if m == n:
                fh.write(f"{first} & {tag}{' ' if not sc[0].isdigit() else ''}{tex(sc)} & none & {tex(note)} \\\\\n")
                first = ""
        fh.write("\\addlinespace[2pt]\n")


def has(n, s):
    v = E[(n, s)]
    return isinstance(v, list) and len(v) > 0


anyset = [n for n in range(1, 14) if any(has(n, s) for s in SETS)]
mlc = [n for n in range(1, 14) if any(has(n, s) for s in ("mob", "inf", "pow"))]
reported = [n for n in range(1, 14) if any(r[0] == "R" for s in SETS if has(n, s) for r in E[(n, s)])]
words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "11", "12", "13"]
with open(OUT / "rules_numbers.tex", "w", encoding="utf-8", newline="\n") as fh:
    fh.write("% generated by make_rules_tables.py; do not edit\n")
    for k, v in (("RuAny", len(anyset)), ("RuMlc", len(mlc)), ("RuMlcNot", 13 - len(mlc)), ("RuRep", len(reported)), ("RuRepC", len(reported)),
                 ("RuMob", sum(has(n, "mob") for n in range(1, 14))), ("RuCpu", sum(has(n, "cpu") for n in range(1, 14))),
                 ("RuSsj", sum(has(n, "ssj") for n in range(1, 14)))):
        fh.write(f"\\newcommand{{\\{k}}}{{{words[v].capitalize() if k.endswith('C') else words[v]}}}\n")
print("any", anyset, "MLCommons", mlc, "must be reported", reported)

with open(HERE / "RULES_EVIDENCE.md", "w", encoding="utf-8", newline="\n") as fh:
    fh.write("# Evidence behind the table of rules\n\n"
             f"Generated by make_rules_tables.py. All sources were opened on {ACCESS}. Notes are paraphrases; section numbers of the\n"
             "MLCommons files are those the files' own numbering option produces. \"None\" means that nothing was found in the text read.\n\n"
             "Status: R must be reported; S set or bounded by the rules; A advised only; n/a no counterpart; Inf. the power rules apply\n"
             "the MLPerf Inference rules (W section 5).\n\n## Sources\n\n| Tag | Rule set | Document | Version | URL | Read |\n|---|---|---|---|---|---|\n")
    for t, (s, title, ver, url, how) in DOCS.items():
        fh.write(f"| {t} | {NAME[s]} | {title} | {ver} | {url} | {how}, {ACCESS} |\n")
    fh.write("\n## Entries\n\n")
    for n, c in enumerate(CONDS, 1):
        fh.write(f"### {n}. {c}\n\n| Rule set | Status | Section | Note | URL | Accessed |\n|---|---|---|---|---|---|\n")
        for s in SETS:
            v = E[(n, s)]
            if v == "na":
                fh.write(f"| {NAME[s]} | n/a | | No counterpart in this benchmark | | |\n")
            elif v == "inf":
                fh.write(f"| {NAME[s]} | Inf. | W5 | Nothing added; the performance rules apply | {DOCS['W'][3]} | {ACCESS} |\n")
            elif not v:
                fh.write(f"| {NAME[s]} | none found | | | {' ; '.join(d[3] for d in DOCS.values() if d[0] == s)} | {ACCESS} |\n")
            else:
                for st, tag, sc, _, note in v:
                    fh.write(f"| {NAME[s]} | {st} | {tag} {sc} | {note} | {DOCS[tag][3]} | {ACCESS} |\n")
        for m, tag, sc, note in NEAR:
            if m == n:
                fh.write(f"| {NAME[DOCS[tag][0]]} | near miss, counted as none | {tag} {sc} | {note} | {DOCS[tag][3]} | {ACCESS} |\n")
        fh.write("\n")
    fh.write("""## Read, but not in the table

| Source | What was read | Note | Accessed |
|---|---|---|---|
| MLPerf Client page, https://mlcommons.org/benchmarks/client/ | The benchmark page (v2.5), through a page reader; direct download returned HTTP 403 | One warm-up run and three performance runs, whose results are averaged; approximate input and output token counts per task. No statement on power source, temperature or background programs was found there. Treated as documentation, not as a rule set | 2 January 2027 |
| MLPerf Client rules for v2.5, https://github.com/mlcommons/mlperf_client/blob/main/rules/MLPerf_Client_Rules_v2.5.md (commit d728dde0, 2 December 2026) | Full text | Submissions are software paths for the application, not results. The rules fix the models, prompt categories, metrics (time to first token, mean tokens per second) and accuracy thresholds. No entry was found for thread count, run order, repetitions, dispersion, temperature, power source, frequency, background load or warm-up | 2 January 2027 |
| MLPerf Client README, https://github.com/mlcommons/mlperf_client (main, commit d728dde0) | Full text | Settings for iterations, warm-up iterations and the delay between iterations | 2 January 2027 |
| SPEC Power and Performance Methodology, 12 June 2025, https://www.spec.org/power/docs/SPEC-Power_and_Performance_Methodology.pdf | Searched, relevant sections read | Guidance for people who design benchmarks, not rules for a tester; not used in the table | 2 January 2027 |

## Could not be read

| Source | State | Consequence |
|---|---|---|
| IEEE 2937-2022, https://standards.ieee.org/ieee/2937/10376/ | Only the public description is free (active, published 14 September 2022, performance benchmarking for AI server systems) | No claim about its contents |
| ISO/IEC TR 42106, https://www.iso.org/standard/86903.html | Page refused automated access (HTTP 403) | Not cited |
| Device fields for MLPerf Mobile (Google sheet linked in M9.5 and M9.8) | Sign-in required (HTTP 401) | A field of that sheet could turn a "none" for MLPerf Mobile into a requirement |
| Two Google documents linked from the power rules (setup, linked in W3, and measurement flow, linked further down) | No longer available (HTTP 410) | Same caution for the power rules |
""")
