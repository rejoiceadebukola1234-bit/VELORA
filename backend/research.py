"""Academic paper search using the free Crossref API."""

import json
import re
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API = "https://api.crossref.org/works"


def fetch_json(url):
    request = Request(url, headers={"User-Agent": "Velora/0.1"})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def to_paper(item):
    authors = [f"{a.get('given', '')} {a.get('family', '')}".strip()
               for a in item.get("author", [])]
    year = (item.get("issued", {}).get("date-parts") or [[None]])[0][0]
    details = [", ".join([a for a in authors if a][:4]),
               (item.get("container-title") or [""])[0],
               str(year or "")]
    return {
        "title": re.sub(r"<[^>]+>", "", (item.get("title") or ["Untitled"])[0]),
        "url": "https://doi.org/" + item.get("DOI", ""),
        "details": " · ".join(d for d in details if d),
    }


def search_papers(query):
    doi = re.search(r"10\.\d{4,9}/\S+", query)
    if doi:
        item = fetch_json(f"{API}/{quote(doi.group(), safe='')}")["message"]
        return [to_paper(item)]
    params = urlencode({"query": query, "rows": 10})
    return [to_paper(i) for i in fetch_json(f"{API}?{params}")["message"]["items"]]
