# Sampling and coding protocol

Written 23 Dec 2026, before any search was run or any document was coded. Changes after this commit are
logged in the "Deviations" section at the end, with the date and the reason.

## Question

How often do recent reports of on-device and edge LLM inference performance state the conditions that,
on the author's own hardware, change the measured result? Two numbers per condition: the share of reports
that state it (prevalence), and the size of the error the author's public data shows when it is not
controlled (magnitude, see `evidence/`).

## Unit of analysis

One document (paper, preprint, or technical report or blog post) that reports at least one performance
number it measured itself. When a document has both a preprint and a venue version, the venue version is
the record and the preprint is used only as the full text when the venue version is not freely readable;
the version coded is recorded.

## Inclusion criteria (all must hold)

1. Dated 1 Jan 2024 to 23 Dec 2026 (venue publication date, or first arXiv version, or post date).
2. Reports at least one measured inference performance number (latency, time to first token, tokens per
   second, energy, power, or peak memory) for a generative transformer language model with at least about
   100 million parameters.
3. The hardware is on-device or edge class: a phone or tablet, a single-board computer, a consumer laptop
   or desktop (CPU, integrated GPU, or a consumer GPU at most 16 GB in a laptop or desktop), an embedded
   module such as Jetson, or an NPU development board.
4. The authors ran the measurement themselves (numbers quoted from other papers do not count).
5. English full text is freely readable (venue open access, author copy, or arXiv version).

## Exclusion criteria

- Results that are only simulated, modelled, or projected (no physical device run).
- Only datacenter or server accelerators (A100, H100, L4, T4, MI-series, TPU, Gaudi, server CPUs).
- Accuracy or quality only, with no performance number.
- Surveys and position papers with no measurement of their own.
- Vision-only, speech-only, or encoder-only models (BERT-class) without a generative LM.

## Strata and quotas

| Stratum | Definition | Quota |
|---|---|---|
| P (peer-reviewed) | Published in a journal, conference, or workshop proceedings | 30 |
| A (preprint) | arXiv only, no venue version found by 23 Dec 2026 | 20 |
| G (grey) | Vendor engineering blog, technical report, or community benchmark write-up | 10 |

Total 60. The quotas were chosen so that the peer-reviewed stratum alone gives a 95% interval about
plus or minus 18 points at 50% prevalence, and the whole sample about plus or minus 13 points.

## Search (sampling frames)

- Frame P and A: OpenAlex works API and arXiv API, queried on 23 Dec 2026 with the queries in
  `corpus/search.py`. Raw responses are saved under `corpus/raw/` with the retrieval date.
  OpenAlex records whose primary location is a repository (arXiv) go to frame A; others go to frame P.
  arXiv records are matched to venue versions by DOI or by normalised title; matched records move to P.
- Frame G: a fixed list of sources (in `corpus/grey_sources.md`): llama.cpp GitHub Discussions and
  benchmark threads, and engineering blogs of Arm, Qualcomm, NVIDIA (Jetson), Google (AI Edge), Apple
  (Machine Learning Research), Intel, MediaTek, Hugging Face, and Microsoft. Candidate posts are found with
  the recorded web queries; every hit is listed in `corpus/grey_candidates.csv`.

## Selection

Each frame is put in a random order with `numpy.random.default_rng(20261223)`. Records are screened in
that order on title and abstract (or the first section for grey items), and the first eligible records up
to the quota are taken. A record that fails a criterion during full-text coding is excluded with the
reason logged and replaced by the next eligible record in the same order. Screening outcomes for every
record looked at are logged in `corpus/screening_log.csv`. Taking the first k eligible records from a
random order is a simple random sample of the eligible records in the frame.

## Coding

Codebook: `CODEBOOK.md`. Every document is coded on every item as 1 (stated), 0 (not stated), or NA (not
applicable, by the rule in the codebook). Every 1 carries a short verbatim evidence span and its location;
every 0 records that the keyword list in the codebook was searched without a hit.

The protocol planned one person coding with a language-model assistant. All coding was instead done by language models, as
described in README.md.

Second pass: a random 20% of included documents (12 of 60, drawn with seed 20261224 after pass 1 is
complete) is re-coded from the full text without access to the pass-1 codes. Agreement is reported per
item and pooled, as percent agreement and Cohen's kappa. Because the same model produced both passes, this
is a test-retest check, not inter-rater agreement, and it is reported that way. Disagreements are resolved by re-reading the evidence spans; the resolved codes are the analysis
codes, and the unresolved pass-1 codes are kept for the agreement statistics.

## Analysis

- Prevalence per item: count of 1 over count of non-NA, with Wilson 95% intervals.
- By stratum (P, A, G) and by year (2024, 2025, 2026), with Wilson intervals. Differences between strata
  are described with intervals; no hypothesis tests are planned beyond Fisher's exact test for P vs A.
- A per-document completeness score: share of applicable items stated.
- Magnitudes: from `evidence/hazard_magnitudes.csv`, only rows with status `recomputed` are quoted as
  numbers in the manuscript; `prose-only` rows are quoted only with that label.

## Tone rule

Results are reported in aggregate. Individual documents are cited neutrally as members of the corpus; no
document is singled out as an example of poor practice.

## Deviations

1. 24 Dec 2026. The OpenAlex daily limit ran out during the first fetch. The remaining pages were fetched the same night with
   the same query.
2. 24 Dec 2026. Eleven open-access documents whose only copy sits behind a bot check were excluded with reason "C5-blocked"
   (data/fulltext_outcomes.csv).
3. 24 Dec 2026. Frame P reached its quota of 30 eligible documents at rank 344, frame A at rank 108 and frame G at rank 37.
   Screening ran on in batches, and five eligible documents beyond the quotas were dropped by rank before analysis.
4. 24 Dec 2026. Two frame-A documents had appeared at a venue by 23 Dec 2026 (MICRO 2026 and DAC 2026). They stay in frame A
   for the sampling design and count as peer-reviewed in the analysis by publication status.
5. 24 Dec 2026. Clarifications R1, R3 and R4 and the strict reading of I9 were added to CODEBOOK.md and applied to all 60
   documents. An earlier rule R2, which counted any stated background software, was withdrawn the same day.
6. 24 Dec 2026. A design-weighted prevalence and the minimum detectable difference between peer-reviewed papers and preprints
   were added to the analysis.
7. 25 Dec 2026. A blind recoding of 12 documents by a person, added on 24 Dec to validate the codes, was dropped. No person
   coded any document. Instead, a script tests the evidence attached to every code (analysis/mechanical_check.py).
8. 25 Dec 2026. The search patterns (data/search_terms.json) and the thresholds were written after the first coding was
   complete. The rule for resolving matches (corpus/EXCEPTION_RULE.md) was written after the matches had been generated and
   before the matched sentences were reviewed. One code changed under it (P_0212 I1).
9. 25 Dec 2026. Conclusions are judged by a miss-rate simulation (analysis/miss_simulation.py), and conclusions that a few wrong
   codes would overturn are not claimed.
10. 26 Dec 2026. A second model coded all 60 documents on I1 to I13 from the saved texts, without access to earlier codes. The 26
   cells that differed from the corrected codes were reread against the codebook, and nine changed. Rule R5 was added, and
   rules R1 and R5 were applied to every document, which changed four more codes.
11. 26 Dec 2026. The doubtful codes were read again and changed only where a written rule requires it. Two codes changed (A_0083 I3
   and I4): the repetitions and error bars belong to a standalone matrix-multiplication microbenchmark. Ten cells that the
   codebook leaves open keep their code (data/ambiguous_cells.csv). Reading the seven codes of 1 among them as 0 moves the
   median from 16.0% to 15.4%.
12. 26 Dec 2026. The codebook allows NA for the thread count only when every reported number runs on a GPU or an NPU. That
   condition had been read in two ways when the document does not say which processor ran the model. It is now written out as
   rule R6 and was applied to all 60 documents. Three codes changed from NA to 0 (A_0054, A_0093, P_0308), two earlier changes
   from 0 to NA were withdrawn (G_0027, P_0065), and one code changed from 0 to NA because its CPU stages belong to
   out-of-scope hardware (A_0053). Thread count is stated in 12 of 43 documents instead of 12 of 39. The median document still
   states 16.0% and 52 of 60 documents still state fewer than one third. Reading the eight documents that name a Jetson or a
   laptop without the processor as NA instead gives 12 of 35, with the same median and the same 52. A_0031 is listed in
   data/ambiguous_cells.csv.
13. 2 Jan 2027. A comparison with six published rule sets was added after all coding was complete (rules/,
   analysis/rule_gap.py). In this comparison, naming any quantization format or bit width counts as stated
   (data/quantization_named.csv). No document code changed.
