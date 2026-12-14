"""Arzon oldindan saralash: AI'ga faqat mos nomzodlar boradi."""
from __future__ import annotations

import hashlib
from urllib.parse import urlsplit, urlunsplit

from . import config


def norm_url(url: str) -> str:
    p = urlsplit(url.strip())
    return urlunsplit((p.scheme.lower(), p.netloc.lower().removeprefix("www."),
                       p.path.rstrip("/"), "", ""))


def url_id(url: str) -> str:
    return hashlib.sha1(norm_url(url).encode()).hexdigest()[:16]


def score(item: dict) -> int:
    text = f"{item.get('title', '')} {item.get('snippet', '')}".lower() + " "
    if any(w in text for w in config.NEGATIVE):
        return 0
    if not any(w in text for w in config.TYPE_WORDS):
        return 0
    core = sum(1 for w in config.CORE if w in text)
    adj = sum(1 for w in config.ADJACENT if w in text)
    extra = sum(1 for w in config.ADJACENT_EXTRA if w in text)
    if core + adj + extra == 0:
        return 0
    title = item.get("title", "").lower()
    in_title = any(w in title for w in config.CORE + config.ADJACENT)
    return core * 3 + adj * 2 + extra + (3 if in_title else 0)


def prefilter(items: list[dict], seen: set[str]) -> list[dict]:
    uniq, ids = [], set()
    for it in items:
        uid = url_id(it["url"])
        if uid in seen or uid in ids:
            continue
        ids.add(uid)
        it["id"] = uid
        it["score"] = score(it)
        if it["score"] > 0:
            uniq.append(it)
    uniq.sort(key=lambda x: x["score"], reverse=True)
    return uniq
