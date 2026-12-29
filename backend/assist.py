"""Autocomplete and spelling correction built from the indexed pages."""

import re
import time
from collections import Counter
from difflib import get_close_matches

from backend.database import list_documents

_cache = {"words": Counter(), "expires": 0.0}


def vocabulary():
    if time.time() > _cache["expires"]:
        words = Counter()
        for doc in list_documents(limit=500):
            text = f"{doc['title']} {doc['content']}".lower()
            words.update(re.findall(r"[a-z]{3,}", text))
        _cache.update(words=words, expires=time.time() + 60)
    return _cache["words"]


def suggest(query, limit=6):
    parts = query.lower().split()
    if not parts:
        return []
    *head, last = parts
    matches = [w for w, _ in vocabulary().most_common()
               if w.startswith(last) and w != last]
    return [" ".join(head + [word]) for word in matches[:limit]]


def correct(query):
    words = vocabulary()
    fixed = []
    for word in query.lower().split():
        close = [] if word in words else get_close_matches(word, words, 1, 0.75)
        fixed.append(close[0] if close else word)
    result = " ".join(fixed)
    return result if result != query.lower().strip() else None
