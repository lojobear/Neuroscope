"""Free, read-only research metadata collection. No model APIs."""
import datetime as dt
import json
import os
import pathlib
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "research.json"
NS = {"a": "http://www.w3.org/2005/Atom"}

def collect():
    query = 'cat:cs.AI AND (ti:reasoning OR ti:benchmark OR ti:autonomy OR ti:consciousness)'
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({
        "search_query": query, "start": 0, "max_results": 20,
        "sortBy": "submittedDate", "sortOrder": "descending"})
    req = urllib.request.Request(url, headers={"User-Agent": "NeuroscopeObservatory/0.1"})
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read(2000000)
    feed = ET.fromstring(raw)
    papers = []
    for e in feed.findall("a:entry", NS):
        item = {k: " ".join((e.findtext("a:"+k, "", NS)).split()) for k in ("id","title","published","updated")}
        if item["id"].startswith(("http://arxiv.org/abs/","https://arxiv.org/abs/")) and item["title"]:
            item["id"] = item["id"].replace("http://", "https://", 1)
            papers.append(item)
    return papers

def main():
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    state = dict(old)
    state.update(last_attempt=now, status="error")
    try:
        papers = collect()
        if not papers:
            raise ValueError("No matching records returned")
        archive = {p["id"]: p for p in old.get("papers", [])}
        archive.update({p["id"]: p for p in papers})
        state.update(status="ok", last_success=now, papers=sorted(archive.values(),key=lambda p:p["published"],reverse=True)[:500], error=None)
    except Exception as exc:
        state["error"] = type(exc).__name__
    state["history"] = (old.get("history", []) + [{"at":now,"status":state["status"]}])[-365:]
    state["source"] = "arXiv metadata; not peer review or capability measurements"
    OUT.parent.mkdir(exist_ok=True)
    temp = OUT.with_suffix(".tmp")
    temp.write_text(json.dumps(state,indent=2)+"\n")
    os.replace(temp,OUT)
    print("Collection:",state["status"])
if __name__ == "__main__":
    main()
