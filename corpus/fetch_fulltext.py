"""Fetch one document's full text and save it as plain text for coding.

    python corpus/fetch_fulltext.py <doc_id> <url>

Saves corpus/fulltext/<doc_id>.txt (git-ignored; documents stay with their publishers) and prints the
URL, byte count and SHA-256 of the saved text, which go into the coding record. PDFs are converted with
pdftotext -layout; HTML is reduced to text by stripping tags. arXiv abs URLs are fetched as PDF.
"""
import hashlib
import html
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "fulltext"
UA = {"User-Agent": "Mozilla/5.0 (research script; llm-bench-audit)"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read(), r.headers.get("Content-Type", "")


def to_text(body, ctype):
    if body[:5] == b"%PDF-" or "pdf" in ctype:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.pdf"
            p.write_bytes(body)
            subprocess.run(["pdftotext", "-layout", str(p), str(Path(d) / "x.txt")], check=True)
            return (Path(d) / "x.txt").read_text(encoding="utf-8", errors="replace")
    s = body.decode("utf-8", errors="replace")
    s = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>|</tr>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n\n", s)


def main(doc_id, url):
    m = re.match(r"https?://arxiv\.org/abs/([\w.]+)", url)
    if m:
        url = f"https://arxiv.org/pdf/{m.group(1)}"
    body, ctype = fetch(url)
    text = to_text(body, ctype)
    OUT.mkdir(exist_ok=True)
    out = OUT / f"{doc_id}.txt"
    out.write_text(text, encoding="utf-8")
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    print(f"url={url}\nchars={len(text)}\nsha256={sha}\nsaved={out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
