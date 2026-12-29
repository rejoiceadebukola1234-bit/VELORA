"""Start Velora: python run.py"""

import gzip
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import os

if os.getenv("VERCEL"):
    # Vercel only allows writing inside /tmp.
    os.environ.setdefault("VELORA_DATA_DIR", "/tmp/velora")

from backend.assist import correct, suggest
from backend.research import search_papers
from backend.config import HOST, PORT
from backend.database import create_document, initialize_database, list_documents
from backend.engine.search_engine import search
from export import INDEX

PAGE = Path(__file__).parent / "frontend" / "index.html"

SAMPLES = [
    ("https://docs.python.org/3/tutorial/", "Python Tutorial",
     "An introduction to Python programming for beginners."),
    ("https://developer.mozilla.org/", "MDN Web Docs",
     "Guides for HTML, CSS and JavaScript web development."),
    ("https://git-scm.com/doc", "Git Documentation",
     "Learn version control with Git: commits, branches and cloning."),
    ("https://sqlite.org/fts5.html", "SQLite FTS5",
     "Full-text search in SQLite with BM25 ranking."),
    ("https://wiki.termux.com/", "Termux Wiki",
     "Using a Linux terminal and packages on Android."),
]


def seed():
    initialize_database()
    if list_documents(limit=1):
        return
    if INDEX.exists():
        with gzip.open(INDEX, "rt", encoding="utf-8") as file:
            for page in json.load(file):
                create_document(**page)
    else:
        for url, title, text in SAMPLES:
            create_document(url=url, title=title, content=text, description=text)


def answer(query):
    data = search(query)
    if query and not data["results"]:
        # Try finishing a half-typed word first, then fixing the spelling.
        guesses = suggest(query, 1)
        fixed = guesses[0] if guesses else correct(query)
        if fixed:
            data = search(fixed)
            data["showing"] = fixed
    return data


class Handler(BaseHTTPRequestHandler):
    def send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self.send(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif url.path == "/research":
            query = parse_qs(url.query).get("q", [""])[0][:200].strip()
            try:
                status, data = 200, search_papers(query) if query else []
            except Exception as error:
                print(f"Research search failed: {error}")
                status, data = 502, []
            self.send(status, "application/json", json.dumps(data).encode())
        elif url.path in ("/search", "/suggest"):
            query = parse_qs(url.query).get("q", [""])[0][:200].strip()
            if url.path == "/suggest":
                data = suggest(query)
            else:
                data = answer(query)
            self.send(200, "application/json", json.dumps(data).encode())
        else:
            self.send(404, "text/plain", b"Not found")


if os.getenv("VERCEL"):
    seed()


if __name__ == "__main__":
    seed()
    print(f"Velora is running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
