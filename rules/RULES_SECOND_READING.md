# Second reading of the rules, 2 January 2027

A separate instance of Claude Opus 5.6 opened the sources and wrote the table below before it opened ours. It then compared the two.
It accepted 59 of the 65 cells of Table 2 (13 conditions, five rule sets) and proposed changes to six. We checked each against the source.

| Cell | Before | After | Kind |
|---|---|---|---|
| 10 Warm-up, MLPerf Inference | none | S I9.7 (one benchmark) | substance |
| 7 Power source, SPEC CPU 2017 | R C4.4.4 | S C3.9.2; R C4.4.4 | substance |
| 8 Frequency, MLPerf Inference | none | none; optional field B5.7 listed as a near miss | wording |
| 9 Background load, MLPerf Mobile | none | none; permitted settings in V listed as a near miss | wording |
| 5 Latency, MLPerf Inference | p90 or p99 | p90, p99 or p99.9 | wording |
| 13 Length, MLPerf Inference | S I4.1.3 | S I4.1.1 and I4.1.3 | wording |

## The table made first

F fixed, R must report, r recommended, NA no counterpart, - nothing found. Section numbers as in RULES_EVIDENCE.md, except that
"subm 1.3.x" means the headings under "Vendor Submission Run Conditions" in document V. The early stopping section of the
Inference rules is numbered 10 here and is Appendix A in the file's own numbering.

```
cols: Mobile | Inference(+submission_rules) | Power (own text) | CPU2017 | ssj2008 | ITU
I1 threads   | - | - (only host core count, subm 5.7) | - | F within base, tester picks 3.6/3.7; R via config 4.1 | F 2.5 number_threads, 2.5.1 warehouses; affinity R 3.3.4.4 | -
I2 order     | F fixed order, paper 6.1 | - (sample order random 4.1.1/5.1, not conditions) | - | F base then peak 3.2.1 | F 2.3.2 load sequence | -
I3 reps      | F 1: subm 1.3.2, rules 5.1 | F 1: sec 3 | - own; same-run 5.9 | F 1.2.1 | F >=3 calibration 2.3.2 | -
I4 dispersion| - | - (CI sets query count, sec 3, 10) | - | - | - (validity limits 2.5.2) | -
I5 percentile| F 3.1 (LLM = mean) | F sec 3 | - | NA | NA/- | -
I6 thermal   | F 20-25C paper 6.1; r ventilation; record temp subm 1.3.3 | R cooling subm_rules 5.7 | - | F 3.9.3 energy runs; R 4.8 | F 2.9, 2.9.1; R 3.3.7 | -
I7 power src | F battery paper 6.1, subm 1.3.4; r full charge | - | F 5.2; R 6.4 | F 3.9.2; R 4.4.4, 4.8 | F 2.8; R 3.3.2, 3.3.4.4 | -
I8 frequency | default settings 2.7 (indirect) | optional field subm_rules 5.7 | R 6.4 (indirect) | R 4.4.2, 4.4.4 | R 3.3.4.3, 3.3.4.4 | -
I9 background| permitted: airplane subm 1.3.4 | - | - | R 3.3, 4.5 | R 3.3.4.5, 2.11.3 | -
I10 warm/cold| load excluded 5.1 (indirect) | load excluded 5.1; 9.7 RAG | - | F 3.8.6 carry-over; 3.2.2 untimed | F 2.5.2 cal 0 warm-up | training only 8.1.1
I11 quant    | R 8.1, 9.5 | R 8.1; subm_rules 5.8 | inherits | NA | NA | training only 8.2.2
I12 version  | R 9.10 | R subm_rules 5.7, 5.10 | inherits | R 4.4.3 | R 3.3.4.4 | -
I13 length   | F dataset 3.1/3.2, no token lengths | F 4.1.1, 4.1.3 | inherits | NA | NA | -
```
