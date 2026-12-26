# Rule for resolving exceptions (committed 25 Dec 2026, after the matches were generated and before the matched sentences were reviewed)

An exception is a code of 0 for which a published search pattern (data/search_terms.json) matched the
document text. Every matched sentence of every exception is listed in corpus/exceptions/ and resolved as
follows.

1. A matched sentence REPORTS the condition if, read with the sentence before and after it, it states the
   condition for the document's eligible edge-class measurements under the codebook definition and its
   clarifications (CODEBOOK.md, version 1.1). For two-part items (I11 format and size, I13 input and output
   length) both parts must be stated, anywhere in the document.
2. Otherwise the sentence gets exactly one reason code:
   - REF: in a reference list or a citation of other work
   - SENSE: the word is used in an unrelated sense (an author name, "fan-out", "background" meaning context,
     "idle" GPU cycles inside a design, "version" of a model or dataset, "GB" of RAM or storage)
   - SPEC: a nominal hardware specification (clock in GHz, memory size) rather than a measurement setting
   - SERVER: belongs to a server or out-of-scope part of the document (rule R1)
   - OTHER-WORK: describes what another system or paper does
   - DESIGN: describes the proposed method's mechanism, not the conditions of the reported measurement
   - MANIPULATION: a condition varied as an experimental arm rather than controlled (I9 strict reading)
   - PARTIAL: states only part of what the item needs (one half of a two-part item; a runtime name without
     version; a model size without format)
   - VAGUE: mentions the topic without stating the condition (for example "results may vary with temperature")
3. If any matched sentence REPORTS the condition, the code is corrected from 0 to 1 with that sentence as
   evidence, logged in data/reconciliation.csv with source "exception review 25 Dec 2026", and every
   analysis is rerun. The number of corrected codes is reported.
4. Codes of 1 are not reviewed under this rule; codes of 0 without a pattern match stay confirmed.
