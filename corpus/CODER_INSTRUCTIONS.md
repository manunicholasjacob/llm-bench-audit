# Instructions for coding one document

Read `PROTOCOL.md` (inclusion and exclusion criteria) and `CODEBOOK.md` (items I1 to I15) in the repo root
first. They are fixed; do not change them.

## For each assigned document (in the rank order given)

1. Find a freely readable full text. In order of preference: the venue's open-access version; the arXiv
   version (search `https://export.arxiv.org/api/query?search_query=ti:"<title words>"` or arXiv listing);
   an author copy. For grey documents, the page itself (for a GitHub Discussion, the opening post only, plus
   any README or script the opening post links as its method; fetch it with
   `gh api graphql` or the discussion URL). Never use a paywall bypass site. Never sign in anywhere.
2. Save it with `python corpus/fetch_fulltext.py <doc_id> <url>` where doc_id is `<stratum>_<rank>` (for
   example `P_0041`). If the tool cannot convert a page, save the text another way into
   `corpus/fulltext/<doc_id>.txt` and record how.
3. Decide eligibility against PROTOCOL.md criteria 1 to 5 and the exclusions, using the full text. If
   ineligible, write the record with `eligible: false` and a one-line reason naming the criterion
   (for example "C3: only A100 server GPUs", "C2: no performance number", "EXCL: simulation only",
   "C5: no free full text found (searched venue, arXiv, author pages)"). Stop there for that document.
4. If eligible, code every item I1 to I15 as 1, 0, or NA by the codebook rules. Search the saved text
   with the item's keywords (case-insensitive) and read the experimental setup, evaluation, and
   appendix sections in full. Code only what is written; do not infer defaults.
   - For each 1: an evidence span of at most 25 words copied verbatim, and its location.
   - For each 0: evidence is "" and location is "searched: <keywords used>".
   - For each NA: one line saying which NA rule applied.
5. Fill the descriptive fields (device_class, accelerator, runtimes, doc_type, n_devices) from the text.

## Record format

Write one JSON file per document to `corpus/coding/<pass>/<doc_id>.json` (pass is given in your task),
UTF-8, with exactly these keys:

```json
{
  "doc_id": "P_0041", "stratum": "P", "rank": 41, "key": "<key from order file>",
  "title": "...", "year": 2026, "venue_or_source": "...",
  "fulltext_url": "<URL actually coded>", "fulltext_version": "venue|arxiv vN|author copy|web page",
  "fulltext_sha256": "<from fetch_fulltext.py>",
  "eligible": true, "exclusion_reason": "",
  "device_class": "...", "accelerator": "...", "runtimes": "...", "doc_type": "...", "n_devices": 1,
  "items": {
    "I1": {"code": 1, "evidence": "...", "location": "Sec. 5.1"},
    "...": {},
    "I15": {"code": 0, "evidence": "", "location": "searched: github, code, artifact, available"}
  },
  "coder_notes": "anything uncertain, in one or two sentences"
}
```

Codes are integers 1 or 0, or the string "NA". If ineligible, `items` is `{}`.

## Rules

- Neutral tone in notes. The record describes what is written, not its quality.
- Do not contact anyone, post anything, or sign in. Read only.
- No heavy local compute: downloading and text conversion only.
- Do not edit any file except your own records and saved full texts.
