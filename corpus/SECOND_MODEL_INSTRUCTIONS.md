# Coding instructions

Read CODEBOOK.md in this folder first. Then code each document you are given, one at a time, from its text file in texts/.

Eligible measurements: inference performance numbers (latency, tokens per second, energy, power, memory) that the document's
authors measured themselves for a generative language model on on-device or edge-class hardware: phone, tablet, single-board
computer, consumer laptop or desktop (CPU, integrated GPU, or a consumer GPU with at most 16 GB), embedded module such as Jetson,
or NPU development board. Datacenter GPUs, server CPUs and larger desktop GPUs are out of scope.

1. Read the WHOLE text file, in consecutive parts if it is long. Do not code from keyword searches alone. Text comes from PDFs,
   so columns and tables may be interleaved; a few reference lists were removed.
2. Code items I1 to I13 as 1, 0 or "NA" by the codebook. Code only what is written. Do not infer from defaults.
3. For each 1 copy a verbatim quote of at most 25 words from the text file that states the condition. For I11 and I13 give two
   quotes, one per part (I11: format, size; I13: input length, output length). If one quote covers both, repeat it.
4. For each NA name the NA rule. For a 0 leave the quote empty.
5. Write out/<doc_id>.json, UTF-8:
   {"doc_id": "...", "items": {"I1": {"code": 1, "quotes": ["..."], "note": "section or table; one short remark if uncertain"}, ... "I13": {...}}}

Use only the files in this folder. Do not open any other folder, do not use the web, do not look at other files in out/.
Neutral notes; the record describes what is written, not its quality.
