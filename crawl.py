"""Velora crawler. Usage: python crawl.py https://example.com [max_pages]"""

import sys
import time
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

from backend.database import (create_document, get_document_by_url,
                              initialize_database, update_document)

AGENT = "VeloraBot/0.1"
DELAY = 1.0


class PageParser(HTMLParser):
    SKIP = {"script", "style", "noscript"}

    def __init__(self):
        super().__init__()
        self.title, self.text, self.links = "", [], []
        self.description = ""
        self.skipping, self.in_title = 0, False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.SKIP:
            self.skipping += 1
        elif tag == "title":
            self.in_title = True
        elif tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        elif tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.description = attrs.get("content") or ""

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skipping:
            self.skipping -= 1
        elif tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skipping and data.strip():
            self.text.append(data.strip())


def fetch(url):
    return urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=20)


def load_robots(start):
    robots = RobotFileParser()
    try:
        with fetch(urljoin(start, "/robots.txt")) as response:
            robots.parse(response.read().decode("utf-8", "replace").splitlines())
    except HTTPError as error:
        if error.code not in (404, 410):
            raise SystemExit(f"Cannot read robots.txt (HTTP {error.code}). Stopping.")
        robots.parse([])
    return robots


def save(url, page):
    title = page.title.strip() or url
    content = " ".join(page.text)
    description = page.description or content[:200]
    existing = get_document_by_url(url)
    if existing:
        update_document(existing["id"], title=title, content=content,
                        description=description)
    else:
        create_document(url=url, title=title, content=content,
                        description=description)


def crawl(start, max_pages=20):
    initialize_database()
    host = urlparse(start).netloc
    robots = load_robots(start)
    queue, seen, saved = [start], {start}, 0

    while queue and saved < max_pages:
        url = queue.pop(0)
        if not robots.can_fetch(AGENT, url):
            continue
        time.sleep(robots.crawl_delay(AGENT) or DELAY)
        try:
            with fetch(url) as response:
                final = response.geturl()
                if (urlparse(final).netloc != host
                        or response.headers.get_content_type() != "text/html"):
                    continue
                charset = response.headers.get_content_charset() or "utf-8"
                html = response.read(2_000_000).decode(charset, "replace")
            page = PageParser()
            page.feed(html)
            save(final, page)
        except Exception as error:
            print(f"Skipped {url}: {error}")
            continue

        saved += 1
        print(f"{saved}. {page.title.strip() or final}")

        for href in page.links:
            link = urldefrag(urljoin(final, href)).url
            parts = urlparse(link)
            if (parts.scheme in ("http", "https") and parts.netloc == host
                    and link not in seen):
                seen.add(link)
                queue.append(link)

    print(f"Done. Saved {saved} pages.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    start = sys.argv[1]
    if urlparse(start).path == "":
        start += "/"
    crawl(start, int(sys.argv[2]) if len(sys.argv) > 2 else 20)
