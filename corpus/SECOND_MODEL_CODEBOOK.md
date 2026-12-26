# Codebook

Each item is coded 1, 0, or NA for the document as a whole.
Code 1 if the document states the condition for the performance numbers it reports, anywhere (main text,
appendix, figure captions, footnotes, or a linked artifact README that the document cites for its setup).
A statement that applies to only some of the reported numbers still counts as 1. Do not infer from
defaults: a value counts only if it is written down.


## Scored items

**I1 Thread count.** 1 if the number of CPU threads (or cores used, or a thread sweep with per-count
results) is stated. NA if every reported number runs on a GPU or NPU with no CPU compute stage reported.
Keywords: thread, core, -t, nthreads, num_threads, affinity, big cores.

**I2 Run order.** 1 if the document states that conditions were randomized, interleaved, counterbalanced,
or alternated, or reports a check for order or drift effects. NA if only one configuration is measured.
Keywords: random, interleav, order, alternat, counterbalanc, drift, sequence.

**I3 Repetitions.** 1 if the number of repeated runs or trials behind a reported performance number is
stated (for example "averaged over 10 runs"). The number of generated tokens alone does not count.
Keywords: runs, repeat, trials, times, iterations, averaged over.

**I4 Dispersion.** 1 if any dispersion statistic is reported for a performance number: standard deviation,
standard error, confidence interval, interquartile range, min and max, or error bars described as such.
Keywords: std, standard deviation, ±, +/-, error bar, confidence, interval, variance, IQR.

**I5 Latency distribution.** 1 if a latency percentile other than the median (p90, p95, p99, max) or a
distribution plot (CDF, box, violin, histogram) is reported. NA if no latency metric is reported (only
throughput, energy, or memory). Keywords: p90, p95, p99, percentile, tail, CDF, distribution, box plot.

**I6 Thermal state.** 1 if device temperature, the cooling setup (fan, heatsink, case, active cooling), a
throttling check, a cool-down between runs, or sustained-run thermal behaviour is stated. Keywords: therm,
temperature, cool, fan, heatsink, throttl, °C.

**I7 Power source or power mode.** 1 if, for a battery-capable device, the charging state, battery level,
or power-saving mode is stated; or, for a device with selectable power modes (Jetson nvpmodel, laptop power
plan, phone performance mode), the mode is stated. NA if the device has neither a battery nor a selectable
power mode (for example a Raspberry Pi or a desktop with default settings and no mode discussed).
Keywords: battery, charg, plugged, power mode, nvpmodel, MAXN, power saving, AC, performance mode.

**I8 Frequency or governor.** 1 if CPU, GPU, or memory clock settings, the DVFS governor, clock locking, or
an explicit statement that default frequency scaling was used is given. Keywords: frequency, GHz, MHz,
governor, DVFS, clock, jetson_clocks, performance governor, locked.

**I9 Background load and isolation.** 1 if the document states how other activity was controlled or
monitored: other apps closed, airplane mode, idle system, CPU pinning or isolation, a check of background
processes, or a measured load level. Keywords: background, idle, isolat, pinn, taskset, airplane, other
processes, closed apps, quiet.

**I10 Warm-up and cold or warm state.** 1 if warm-up runs are stated (and whether discarded), or cold-start
(first run, model load) is reported separately from warm runs, or the cache state (page cache, file cache,
model preloaded) is stated. Keywords: warm, cold, first run, load time, cache, preload, discard.

**I11 Quantization byte accounting.** 1 if, for quantized models, both the exact quantization format or
scheme (for example Q4_K_M, INT4 group size 128, AWQ 4-bit) and the model size in bytes or bits per weight
are stated. NA if no quantized model is measured. Keywords: Q4, INT4, INT8, GGUF, quant, bits per weight,
bpw, GB, MB, model size.

**I12 Runtime version.** 1 if the inference framework is named together with a version number, release,
or commit. Keywords: version, v0., commit, release, build, b followed by digits.

**I13 Prompt and output length.** 1 if both the input (prompt or context) length and the output (generated)
length behind the performance numbers are stated. Keywords: prompt, input length, context, tokens,
prefill, decode, output length, generated.

## Clarifications

- R1. Code items on the eligible edge-class measurements only. A statement that belongs to a server or
  out-of-scope section of the same document (for example an A100 or RTX 4090 run) does not count.
- R3. For I10, a statement that model loading is included in or excluded from the reported time counts.
- I9 strict reading. I9 is 1 only if other activity was removed, held idle, isolated, fixed at a stated
  level for all runs, or monitored. A statement that background software was running (for example
  "Defender: Running") is 0. A background load applied in only one experimental arm is a manipulation,
  not control, and is 0.
- I2 codes practice: it is 1 only if the order was randomized, interleaved, counterbalanced or checked.
  A stated fixed order is 0.
