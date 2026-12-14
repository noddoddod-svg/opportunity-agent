"""Asosiy oqim: yig'ish -> saralash -> AI tekshiruvi -> yetkazish."""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import config, llm, notify, scoring, sources

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def today_local() -> date:
    return (datetime.now(timezone.utc) + timedelta(hours=config.UTC_OFFSET_HOURS)).date()


# ---------------------------------------------------------------- holat (ko'rilganlar)
def load_seen(path: Path) -> dict[str, str]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_seen(path: Path, seen: dict[str, str], today: date) -> None:
    keep_from = (today - timedelta(days=config.SEEN_DAYS)).isoformat()
    pruned = {k: v for k, v in seen.items() if v >= keep_from}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(pruned, indent=0), encoding="utf-8")


# ---------------------------------------------------------------- tahlil
def _valid_date(s) -> date | None:
    try:
        return date.fromisoformat(str(s))
    except Exception:
        return None


def analyze_candidates(cands: list[dict], today: date) -> tuple[list[dict], str]:
    """AI orqali tekshiradi. AI bo'lmasa, oddiy zaxira rejimi."""
    by_id = {c["id"]: c for c in cands}
    results, used = [], set()
    for i in range(0, len(cands), config.LLM_BATCH):
        batch = cands[i:i + config.LLM_BATCH]
        data, name = llm.analyze(batch, today.isoformat(), log)
        if not data:
            continue
        used.add(name)
        for r in data:
            if not isinstance(r, dict) or r.get("id") not in by_id:
                continue
            try:
                rel = int(r.get("relevance", 0))
            except (TypeError, ValueError):
                rel = 0
            results.append({
                "id": r["id"], "relevance": max(0, min(10, rel)),
                "kind": r.get("kind") or "other",
                "title": r.get("title") or by_id[r["id"]]["title"],
                "org": r.get("org"), "country": r.get("country"),
                "deadline": r.get("deadline") or "noma'lum",
                "funding": r.get("funding"), "requirements": r.get("requirements"),
                "why": r.get("why"), "url": by_id[r["id"]]["url"],
            })
    if results:
        return results, "+".join(sorted(used))

    # Zaxira: AI ishlamadi. Faqat sarlavha va havola yuboriladi.
    fallback = [{
        "id": c["id"], "relevance": min(10, c["score"]), "kind": "other",
        "title": c["title"], "org": None, "country": None, "deadline": "noma'lum",
        "funding": "noma'lum", "requirements": "AI ishlamadi, havolani oching",
        "why": c["snippet"][:160], "url": c["url"],
    } for c in cands]
    return fallback, "AI'siz"


def select(results: list[dict], today: date) -> list[dict]:
    good = []
    for r in results:
        if r["relevance"] < config.MIN_RELEVANCE:
            continue
        d = _valid_date(r["deadline"])
        if d and d < today:      # muddati o'tgan
            continue
        good.append(r)
    far = date.max
    good.sort(key=lambda r: (-r["relevance"], _valid_date(r["deadline"]) or far))
    return good[:config.MAX_ITEMS]


# ---------------------------------------------------------------- main
def run(dry: bool = False, data_dir: Path = DATA) -> int:
    today = today_local()
    seen_path = data_dir / "seen.json"
    seen = load_seen(seen_path)

    feed_items, h1 = sources.fetch_feeds(log)
    search_items, h2 = sources.fetch_search(today, log)
    health = h1 + h2

    ranked = scoring.prefilter(feed_items + search_items, set(seen))
    cands = ranked[:config.MAX_CANDIDATES]
    log(f"nomzodlar: jami {len(feed_items) + len(search_items)}, mos {len(ranked)}, tekshiriladi {len(cands)}")

    for c in cands:
        c["page"] = sources.page_text(c["url"])

    results, ai = analyze_candidates(cands, today) if cands else ([], "")
    chosen = select(results, today)
    health.append(f"AI: {ai or 'ishlatilmadi'}")
    health_line = "Manbalar: " + " · ".join(health)

    date_str = today.strftime("%d.%m.%Y")
    text = notify.build_digest_html(chosen, date_str, health_line)
    payload = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "date": today.isoformat(), "count": len(chosen),
        "items": chosen, "health": health_line,
    }

    if dry:
        print(text)
        return 0

    notify.write_files(payload, data_dir)

    # Ko'rilgan deb belgilash: tekshirilgan, lekin mos kelmaganlar va yuborilganlar.
    # Mos kelgan-u, joy yetmaganlari ertaga qayta chiqishi uchun belgilanmaydi.
    sent_ids = {c["id"] for c in chosen}
    overflow = {r["id"] for r in results
                if r["relevance"] >= config.MIN_RELEVANCE and r["id"] not in sent_ids
                and not ((_valid_date(r["deadline"]) or date.max) < today)}
    judged = {r["id"] for r in results} if ai != "AI'siz" else sent_ids
    for uid in (judged - overflow) | sent_ids:
        seen[uid] = today.isoformat()
    save_seen(seen_path, seen, today)

    statuses = {
        "telegram": notify.send_telegram(text, log),
        "email": notify.send_email(f"Imkoniyatlar · {date_str} ({len(chosen)} ta)", text, log),
    }
    for name, st in statuses.items():
        log(f"{name}: " + {True: "yuborildi", False: "XATO", None: "sozlanmagan"}[st])
    configured = [s for s in statuses.values() if s is not None]
    if not configured:
        log("Hech bir kanal sozlanmagan (TELEGRAM_* yoki GMAIL_*).")
    return 1 if (False in statuses.values()) else 0


def main(argv: list[str]) -> int:
    return run(dry="--dry" in argv)
