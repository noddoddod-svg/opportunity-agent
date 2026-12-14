"""Nomzod e'lonlarni yig'ish: RSS lentalar + DuckDuckGo qidiruvi + sahifa matni."""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone

from . import config

UA = "Mozilla/5.0 (compatible; OpportunityAgent/1.0)"


def _clean(text: str, limit: int = 600) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def fetch_feeds(log) -> tuple[list[dict], list[str]]:
    """Qaytaradi: (nomzodlar, sog'liq hisoboti)."""
    import feedparser

    out, ok, bad = [], 0, []
    cutoff = datetime.now(timezone.utc) - timedelta(days=config.FEED_MAX_AGE_DAYS)
    for name, url in config.FEEDS:
        try:
            feed = feedparser.parse(url, agent=UA)
            entries = feed.entries or []
            if not entries:
                raise RuntimeError("bo'sh yoki ochilmadi")
            for e in entries:
                link = getattr(e, "link", "")
                if not link:
                    continue
                pub = getattr(e, "published_parsed", None) or getattr(e, "updated_parsed", None)
                if pub:
                    when = datetime(*pub[:6], tzinfo=timezone.utc)
                    if when < cutoff:
                        continue
                out.append({
                    "title": _clean(getattr(e, "title", ""), 200),
                    "url": link,
                    "snippet": _clean(getattr(e, "summary", "")),
                    "source": name,
                })
            ok += 1
        except Exception as exc:  # bitta lenta qulasa, qolganlari ishlayveradi
            bad.append(name)
            log(f"[lenta] {name}: {exc}")
    health = [f"RSS {ok}/{len(config.FEEDS)}"]
    if bad:
        health.append("ishlamadi: " + ", ".join(bad))
    return out, health


def build_queries(today) -> list[str]:
    queries = [f.format(t=t) for t in config.SEARCH_TOPICS for f in config.SEARCH_FORMS]
    n = len(queries)
    per = min(config.SEARCHES_PER_DAY, n)
    start = (today.toordinal() * per) % n
    return [queries[(start + i) % n] for i in range(per)]


def fetch_search(today, log) -> tuple[list[dict], list[str]]:
    try:
        try:
            from ddgs import DDGS
        except ImportError:  # eski nom
            from duckduckgo_search import DDGS
    except ImportError:
        log("[qidiruv] ddgs o'rnatilmagan")
        return [], ["qidiruv: ddgs yo'q"]

    out, ok, total = [], 0, 0
    for q in build_queries(today):
        total += 1
        try:
            results = DDGS().text(q, max_results=config.SEARCH_RESULTS_EACH, timelimit="m") or []
            for r in results:
                url = r.get("href") or r.get("url") or ""
                if url:
                    out.append({
                        "title": _clean(r.get("title", ""), 200),
                        "url": url,
                        "snippet": _clean(r.get("body", "")),
                        "source": "search",
                    })
            ok += 1
        except Exception as exc:
            log(f"[qidiruv] '{q}': {exc}")
        time.sleep(1.5)  # bepul qidiruvni ortiqcha qistamaslik uchun
    return out, [f"qidiruv {ok}/{total}"]


def page_text(url: str, limit: int = 3500) -> str:
    """Sahifaning ochiq matni. Xato bo'lsa bo'sh qaytaradi."""
    import requests
    from bs4 import BeautifulSoup

    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=12)
        ctype = r.headers.get("content-type", "")
        if r.status_code != 200 or "html" not in ctype:
            return ""
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "form", "noscript"]):
            tag.decompose()
        return re.sub(r"\s+", " ", soup.get_text(" ")).strip()[:limit]
    except Exception:
        return ""
