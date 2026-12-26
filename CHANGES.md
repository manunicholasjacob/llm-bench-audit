# Changes

## 1.0.1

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
