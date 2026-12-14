"""
JARVIS plagini: kunlik imkoniyatlar (stajirovka, PhD, konferensiya, stipendiya).

Agent GitHub Actions'da har kuni ishlaydi va data/latest.json'ni yangilaydi.
Bu plagin o'sha faylni o'qib, Jarvis orqali aytib beradi va panelda ro'yxatni ko'rsatadi.

O'RNATISH: shu faylni Jarvis'ning plugins/ papkasiga tashlang va Jarvis'ni qayta yoqing.
"""
import json
import os
import time

# ---- SOZLASH ---------------------------------------------------------------
# <USERNAME> va <REPO> o'rniga o'z GitHub nomingiz va repo nomini yozing.
# Yoki OPPORTUNITIES_URL muhit o'zgaruvchisi orqali bering.
LATEST_URL = os.environ.get(
    "OPPORTUNITIES_URL",
    "https://raw.githubusercontent.com/<USERNAME>/<REPO>/main/data/latest.json",
)
# Repo maxfiy (private) bo'lsa, GitHub token kerak (faqat o'qish huquqi):
GITHUB_TOKEN = os.environ.get("OPPORTUNITIES_GITHUB_TOKEN", "")
# -----------------------------------------------------------------------------

PLUGIN = {
    "name": "opportunities",
    "description": (
        "Reads today's digest of research internships, PhD positions, scholarships, "
        "conferences, summer schools and industry internships abroad that the user's "
        "daily opportunity agent collected. Use when the user asks about today's or new "
        "opportunities, imkoniyatlar, stajirovka, konferensiya, PhD o'rinlari, stipendiya, "
        "grant, or says 'bugun qanday imkoniyatlar bor'. Do NOT use web_search for this."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "count": {
                "type": "INTEGER",
                "description": "How many top opportunities to read aloud (default 3, max 5).",
            },
        },
        "required": [],
    },
}


def _cache_path():
    try:
        from core import paths
        d = paths.memory_dir()
        d.mkdir(parents=True, exist_ok=True)
        return d / "opportunities_latest.json"
    except Exception:
        return None


def _load():
    """Internetdan o'qiydi; bo'lmasa oxirgi saqlangan nusxani ishlatadi."""
    cache = _cache_path()
    if "<USERNAME>" not in LATEST_URL:
        try:
            import requests
            headers = {"Authorization": f"token {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}
            r = requests.get(LATEST_URL, headers=headers, timeout=(3, 6))
            if r.status_code == 200:
                data = r.json()
                if cache:
                    try:
                        cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                    except Exception:
                        pass
                return data, True
        except Exception:
            pass
    if cache and cache.exists():
        try:
            return json.loads(cache.read_text(encoding="utf-8")), False
        except Exception:
            pass
    return None, False


def run(parameters: dict, player=None, session_memory=None) -> str:
    try:
        if "<USERNAME>" in LATEST_URL:
            return ("Sir, opportunities plaginida GitHub manzili hali sozlanmagan. "
                    "plugins/opportunities.py ichidagi LATEST_URL'ni to'ldiring.")
        try:
            n = int((parameters or {}).get("count") or 3)
        except (TypeError, ValueError):
            n = 3
        n = max(1, min(5, n))

        data, fresh = _load()
        if not data:
            return "Sir, imkoniyatlar ro'yxatini hozir ololmadim. Internetni yoki GitHub manzilini tekshiring."

        items = data.get("items") or []
        date = data.get("date", "")
        if not items:
            return f"Sir, {date} uchun sizning yo'nalishingizga mos yangi imkoniyat topilmadi."

        # Panelda to'liq ro'yxat
        if player:
            try:
                lines = []
                for i, it in enumerate(items, 1):
                    lines.append(f"{i}. {it.get('title')}")
                    lines.append(f"   Muddat: {it.get('deadline')} | {it.get('funding')}")
                    lines.append(f"   Talablar: {it.get('requirements')}")
                    lines.append(f"   {it.get('url')}")
                    lines.append("")
                player.show_content(f"IMKONIYATLAR {date}", "\n".join(lines)[:4000])
            except Exception:
                pass

        # Ovozli qisqa javob
        spoken = []
        for it in items[:n]:
            dl = it.get("deadline")
            tail = f", muddati {dl}" if dl and dl != "noma'lum" else ""
            spoken.append(f"{it.get('title')}{tail}")
        head = f"Sir, {date} uchun {len(items)} ta imkoniyat bor."
        if not fresh:
            head = f"Sir, internet yo'q, oxirgi saqlangan ro'yxat ({date}). " + f"{len(items)} ta imkoniyat bor."
        extra = " To'liq ro'yxat panelda." if player else ""
        return head + " Eng muhimlari: " + "; ".join(spoken) + "." + extra
    except Exception as e:
        return f"Sir, opportunities plagini xato berdi: {e}"
