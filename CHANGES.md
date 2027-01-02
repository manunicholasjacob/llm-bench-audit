# Changes

## 1.1.0 (2 January 2027)

- `rules/`: new. Entries of six published rule sets for the 13 conditions, and the record of a second reading.
- `analysis/rule_gap.py`: new. Audited reports against the conditions that a rule set requires to be reported, and a
  simulation of coding errors in both directions.
- `data/quantization_named.csv`: new. What each of the 31 documents coded 0 for quantization does name (format or bit width).
- Labels: "Quantization bytes" is now "Quantization format and size", as in the paper. The idle-power comparison is
  described as five jobs on three dates (1.0.1: "five days"). The wording for the phone measurement no longer says that
  the phone was charging.
- `check.py` also checks the table of rules and `rule_gap.py`; `expected/gap.json` is new.
- The table of effects is Table S6 of the supplement (1.0.1: Table S2), and two generated tables number the items 1 to 15
  instead of I1 to I15. In the figure and tables, items 14 and 15 are called "Device and processor" and "Code or data linked".
- Table of effects, thermal state: the repeated runs are no longer described as "entered at different temperatures". In
  five of the 46 groups all runs started at the same temperature. The values did not change.
- `data/unmatched_quotes.csv`: the cause given for P_0067 I4 was corrected.
- `PROTOCOL.md`: deviation 13 records the comparison with the rules. `README.md` has the new title of the paper.
- No document code (1, 0 or NA) changed, and all counts of 1.0.1 are the same. In the scripts of 1.0.1, only labels and the
  new checks changed.

## 1.0.1 (26 December 2026)

- Thread count (I1): the NA rule is written out as rule R6 in `CODEBOOK.md` and applied to every document. When a document
  does not say which processor ran the model, the code is 0. Final codes that differ from 1.0.0: A_0054, A_0093, G_0027,
  P_0065 and P_0308 (NA to 0) and A_0053 (0 to NA). Thread count is stated in 12 of 43 documents (1.0.0: 12 of 39).
- Median share of conditions stated (16%), documents below one third (52 of 60) and run order (0 of 58) are unchanged. The
  upper end of the bootstrap interval of the median is 18% (1.0.0: 19%). Scored codes: 733 (1.0.0: 729).
- `data/ambiguous_cells.csv`: G_0027 and P_0308 are now covered by rule R6 and were removed; A_0031 was added.
- `data/unmatched_quotes.csv`: the row for P_0212 I11 was removed, because that code is 0, and the references to a file that
  is not part of the release were dropped.
- `PROTOCOL.md`: deviation 12 records the change. `CODEBOOK.md` rule R5: the last sentence now describes the reported
  sensitivity as it is computed.
- `README.md`: which SHA-256 values are for LF line endings, and the running time of `check.py`.
- `expected/`: regenerated. arXiv identifiers in the document table now link to arXiv.
