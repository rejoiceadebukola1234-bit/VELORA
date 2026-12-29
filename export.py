"""Save indexed pages to a file that can be committed: python export.py"""

import gzip
import json
from pathlib import Path

from backend.database import list_documents

INDEX = Path(__file__).parent / "index" / "pages.json.gz"
FIELDS = ("url", "title", "content", "description")

if __name__ == "__main__":
    pages = [{key: doc[key] for key in FIELDS}
             for doc in list_documents(limit=500)]
    INDEX.parent.mkdir(exist_ok=True)
    with gzip.open(INDEX, "wt", encoding="utf-8") as file:
        json.dump(pages, file)
    print(f"Saved {len(pages)} pages ({INDEX.stat().st_size // 1024} KB)")
