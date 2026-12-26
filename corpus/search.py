"""Build the sampling frames for the audit (PROTOCOL.md, "Search").

Frame P and A come from the OpenAlex works API and the arXiv API. Raw responses are saved under
corpus/raw/ with the retrieval date, so the frames can be rebuilt without querying again:

    python corpus/search.py fetch     # query the APIs (needs network), save raw JSON / Atom
    python corpus/search.py frames    # rebuild corpus/frame_P.csv and corpus/frame_A.csv from raw/

No personal identifier is sent to either API.
"""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
UA = {"User-Agent": "llm-bench-audit/0.1 (research script)"}

DEVICE = ['"on-device"', '"edge device"', '"edge devices"', 'smartphone', 'smartphones',
          '"mobile device"', '"mobile devices"', '"mobile phone"', '"mobile phones"',
          '"Raspberry Pi"', 'Jetson', '"edge hardware"', '"consumer hardware"', 'laptop',
          '"resource-constrained devices"', '"edge LLM"', '"on-device LLM"']
MODEL = ['"large language model"', '"large language models"', 'LLM', 'LLMs',
         '"small language model"', '"small language models"']
PERF = ['latency', 'throughput', '"tokens per second"', 'energy', '"inference speed"',
        'benchmark', 'benchmarking']

OA_QUERY = "({}) AND ({}) AND ({})".format(" OR ".join(DEVICE), " OR ".join(MODEL), " OR ".join(PERF))


def get(url, tries=6):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or k == tries - 1:
                raise
            time.sleep(10 * (k + 1))


def fetch_openalex():
    out = RAW / "openalex"
    out.mkdir(parents=True, exist_ok=True)
    page = 0
    base = "https://api.openalex.org/works"
    while True:
        page += 1
        if (out / f"page_{page:03d}.json").exists():
            continue
        params = {
            "filter": "publication_year:2024-2026,title_and_abstract.search:" + OA_QUERY,
            "per-page": "200",
            "page": str(page),
            "select": "id,doi,title,publication_date,publication_year,type,primary_location,"
                      "locations,abstract_inverted_index,open_access,authorships",
        }
        url = base + "?" + urllib.parse.urlencode(params)
        data = json.loads(get(url))
        if not data["results"]:
            break
        (out / f"page_{page:03d}.json").write_text(json.dumps(data), encoding="utf-8")
        if page * 200 >= data["meta"]["count"]:
            break
        time.sleep(3)
    (out / "query.txt").write_text(OA_QUERY + "\nretrieved " + time.strftime("%Y-%m-%d") + "\n",
                                   encoding="utf-8")


ARXIV_Q = ("(abs:\"on-device\" OR abs:\"edge device\" OR abs:smartphone OR abs:\"mobile device\" OR "
           "abs:\"Raspberry Pi\" OR abs:Jetson OR abs:laptop OR abs:\"consumer hardware\") AND "
           "(abs:LLM OR abs:\"large language model\" OR abs:\"small language model\") AND "
           "(abs:latency OR abs:throughput OR abs:\"tokens per second\" OR abs:energy OR abs:benchmark) "
           "AND submittedDate:[202401010000 TO 202612232359]")


def fetch_arxiv():
    out = RAW / "arxiv"
    out.mkdir(parents=True, exist_ok=True)
    start, step = 0, 200
    while True:
        params = {"search_query": ARXIV_Q, "start": str(start), "max_results": str(step),
                  "sortBy": "submittedDate", "sortOrder": "ascending"}
        body = get("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params))
        (out / f"page_{start // step:03d}.xml").write_bytes(body)
        n = body.count(b"<entry>")
        if n == 0 or start > 6000:
            break
        start += step
        time.sleep(3.5)
    (out / "query.txt").write_text(ARXIV_Q + "\nretrieved " + time.strftime("%Y-%m-%d") + "\n",
                                   encoding="utf-8")


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def abstract_from_inverted(inv):
    if not inv:
        return ""
    pos = {}
    for w, idx in inv.items():
        for i in idx:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def is_repository(loc):
    src = (loc or {}).get("source") or {}
    return src.get("type") == "repository" or "arxiv" in (src.get("display_name") or "").lower()


def arxiv_id_of(work):
    for loc in work.get("locations") or []:
        u = (loc.get("landing_page_url") or "") + " " + (loc.get("pdf_url") or "")
        m = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})", u)
        if m:
            return m.group(1)
    m = re.search(r"10\.48550/arxiv\.(\d{4}\.\d{4,5})", (work.get("doi") or "").lower())
    return m.group(1) if m else ""


def build_frames():
    recs_p, recs_a = {}, {}
    for f in sorted((RAW / "openalex").glob("page_*.json")):
        for w in json.loads(f.read_text(encoding="utf-8"))["results"]:
            pl = w.get("primary_location") or {}
            venue_locs = [l for l in (w.get("locations") or []) if not is_repository(l)]
            rec = {
                "openalex_id": w["id"].rsplit("/", 1)[-1],
                "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
                "arxiv_id": arxiv_id_of(w),
                "title": (w.get("title") or "").replace("\n", " ").strip(),
                "date": w.get("publication_date") or "",
                "year": w.get("publication_year") or "",
                "type": w.get("type") or "",
                "venue": ((pl.get("source") or {}).get("display_name") or ""),
                "oa_url": (w.get("open_access") or {}).get("oa_url") or "",
                "abstract": abstract_from_inverted(w.get("abstract_inverted_index"))[:1500],
            }
            if not rec["title"]:
                continue
            if venue_locs and not is_repository(pl):
                recs_p[norm_title(rec["title"])] = rec
            else:
                recs_a.setdefault(norm_title(rec["title"]), rec)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for f in sorted((RAW / "arxiv").glob("page_*.xml")):
        root = ET.fromstring(f.read_bytes())
        for e in root.findall("a:entry", ns):
            title = " ".join((e.findtext("a:title", "", ns) or "").split())
            aid = re.sub(r"v\d+$", "", (e.findtext("a:id", "", ns) or "").rsplit("/", 1)[-1])
            doi_el = e.find("{http://arxiv.org/schemas/atom}doi")
            key = norm_title(title)
            if key in recs_p:
                if not recs_p[key]["arxiv_id"]:
                    recs_p[key]["arxiv_id"] = aid
                continue
            rec = recs_a.get(key) or {
                "openalex_id": "", "doi": doi_el.text if doi_el is not None else "",
                "arxiv_id": aid, "title": title,
                "date": (e.findtext("a:published", "", ns) or "")[:10],
                "year": (e.findtext("a:published", "", ns) or "")[:4], "type": "preprint",
                "venue": "arXiv", "oa_url": f"https://arxiv.org/abs/{aid}",
                "abstract": " ".join((e.findtext("a:summary", "", ns) or "").split())[:1500],
            }
            rec["arxiv_id"] = rec["arxiv_id"] or aid
            recs_a[key] = rec
    # arXiv records whose DOI points at a venue version move to P (PROTOCOL.md)
    for key in list(recs_a):
        d = recs_a[key]["doi"].lower()
        if d and not d.startswith("10.48550"):
            recs_p.setdefault(key, recs_a.pop(key))
    fields = ["openalex_id", "doi", "arxiv_id", "title", "date", "year", "type", "venue", "oa_url",
              "abstract"]
    for name, recs in (("frame_P.csv", recs_p), ("frame_A.csv", recs_a)):
        rows = sorted(recs.values(), key=lambda r: (r["openalex_id"] or "~", r["arxiv_id"], r["title"]))
        with open(HERE / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        print(name, len(rows))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "frames"
    if cmd == "fetch":
        fetch_openalex()
        fetch_arxiv()
    build_frames()
