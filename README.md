# llm-bench-audit

Data and code for "Do on-device language-model benchmarks state the conditions that benchmark rules cover? An audit of 60
reports against six rule sets": 60 reports of on-device language-model performance (2024 to 2026), coded for 13
measurement conditions with evidence attached to every code, and the entries of six published rule sets for the same
conditions.

## Check the numbers

    pip install -r requirements.txt
    python check.py

This takes one to three minutes. It reruns the analysis in a temporary directory, compares every generated value and table with
the ones in the paper (`expected/`), and runs separate recomputations. It ends with `PASS` or a list of failures.

## How the documents were coded

Large language models did the coding. Claude Opus 5.5 coded every document from its full text and repeated 12 of them
without access to the first codes. Claude Sonnet 5.6 then coded all 60 without seeing any earlier code. Claude Opus 5.6
settled the differences by rereading the passages against the codebook. Every change is logged with its reason in
`data/reconciliation.csv`. Claude Opus 5.6 also read the benchmark rules and made the entries in `rules/`.

## Contents

| Path | Content |
|---|---|
| `CHANGES.md` | What changed between versions |
| `PROTOCOL.md`, `CODEBOOK.md` | Search, selection and coding rules, with dated changes |
| `corpus/order_*.csv`, `corpus/frame_*.csv` | Sampling frames in their random order |
| `corpus/screening_log.csv` | Decision and reason for every record screened |
| `corpus/coding/` | Coding records: `pass1` (first pass), `pass2` (repeat of 12), `second_model` |
| `corpus/exceptions/` | Reason given for every search match on a code of 0 |
| `data/codes_final.csv` | Final codes, one row per document |
| `data/reconciliation.csv` | Every change from the first pass, with reason |
| `data/quantization_named.csv` | Format or bit width named by each of the 31 documents coded 0 for quantization (read by Claude Opus 5.6) |
| `data/ambiguous_cells.csv` | Codes the codebook leaves open, with the other reading |
| `data/search_terms.json` | Search patterns per item |
| `data/exception_sentences.csv` | Each match with a few words of context and its reason |
| `analysis/`, `verify/` | Analysis scripts and separately written recomputations |
| `analysis/rule_gap.py` | Reports against the conditions that rules require to be reported, and the two-way error simulation (Sections 4.2 and 4.4) |
| `rules/` | Entries of six rule sets for the 13 conditions with sections and links, the script that holds them, and the record of a second reading |
| `evidence/` | Raw measurements behind Table S6, and `table_s2.py`, which recomputes them |
| `expected/` | Values and tables as used in the paper |

Codes are 1 (stated), 0 (not stated) or NA (not applicable). Document identifiers give the frame (P peer-reviewed, A
preprint, G vendor or community) and the position in the random order.

## What is not included

- **Full texts.** They belong to their publishers. Each coding record gives the URL and the SHA-256 of the text that was
  coded. Hashes are for LF line endings, except G_0009, G_0011, G_0013, G_0024, G_0027 and G_0030, which are for the file
  as saved.
- **Abstracts and raw API responses.** The frames list identifiers, titles and links; `corpus/search.py` holds the
  queries.
- **Longer passages.** Evidence spans are at most about 25 words, and matches carry up to four words on each side.
- **Local file paths** in some measurement files were cut to the file name.

To rerun the quote check, the search-list check and the wrong-document test, save the texts with
`python corpus/fetch_fulltext.py <doc_id> <url>`, then run `analysis/mechanical_check.py` and `analysis/gate_tests.py`.
Pages may have changed since December 2026, so compare the SHA-256 first.

## Licence

Code: MIT (`LICENSE`). Data and documentation: CC BY 4.0 (`LICENSE-DATA`). Quoted spans and titles remain the property of
their authors and publishers and are included for verification only.

## Citation

Please cite the archived copy: https://doi.org/10.5281/zenodo.25665698 (all versions). See `CITATION.cff`.
