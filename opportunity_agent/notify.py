"""Yetkazish: Telegram, Gmail, fayl (Jarvis va desktop uchun)."""
from __future__ import annotations

import html
import json
import smtplib
from email.message import EmailMessage
from pathlib import Path

from . import config

EMOJI = {
    "phd": "🎓", "postdoc": "🎓", "research_internship": "🧪",
    "industry_internship": "🏭", "conference": "🎤", "summer_school": "🏫",
    "scholarship": "💰", "other": "📌",
}


def _e(x) -> str:
    return html.escape(str(x or "noma'lum"))


def format_item_html(it: dict) -> str:
    lines = [f"{EMOJI.get(it.get('kind'), '📌')} <b>{_e(it.get('title'))}</b>"]
    place = ", ".join(p for p in (it.get("org"), it.get("country")) if p and p != "noma'lum")
    if place:
        lines.append(f"🏛 {_e(place)}")
    lines.append(f"⏰ Muddat: {_e(it.get('deadline'))} · 💰 {_e(it.get('funding'))}")
    lines.append(f"✅ Talablar: {_e(it.get('requirements'))}")
    if it.get("why"):
        lines.append(f"💡 {_e(it['why'])}")
    lines.append(f"🔗 {_e(it['url'])}")
    return "\n".join(lines)


def build_digest_html(items: list[dict], date_str: str, health: str) -> str:
    if items:
        head = f"<b>Bugungi imkoniyatlar · {date_str}</b> ({len(items)} ta)"
        body = "\n\n".join(format_item_html(i) for i in items)
    else:
        head = f"<b>{date_str}</b>"
        body = "Bugun sizning yo'nalishingizga mos yangi imkoniyat topilmadi."
    return f"{head}\n\n{body}\n\n<i>{_e(health)}</i>"


def send_telegram(text_html: str, log) -> bool | None:
    """True = yuborildi, False = xato, None = sozlanmagan."""
    import requests

    token, chat = config.env("TELEGRAM_BOT_TOKEN"), config.env("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return None
    chunks, cur = [], ""
    for block in text_html.split("\n\n"):
        if len(cur) + len(block) + 2 > 3800:
            chunks.append(cur)
            cur = ""
        cur += ("\n\n" if cur else "") + block
    if cur:
        chunks.append(cur)
    try:
        for c in chunks:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat, "text": c, "parse_mode": "HTML",
                      "disable_web_page_preview": True},
                timeout=30,
            )
            if r.status_code != 200:
                log(f"[telegram] HTTP {r.status_code}: {r.text[:200]}")
                return False
        return True
    except Exception as exc:
        log(f"[telegram] {exc}")
        return False


def send_email(subject: str, text_html: str, log) -> bool | None:
    addr, pwd = config.env("GMAIL_ADDRESS"), config.env("GMAIL_APP_PASSWORD")
    if not addr or not pwd:
        return None
    to = config.env("EMAIL_TO") or addr
    body_html = "<div style='font-family:sans-serif;max-width:640px'>" + \
        text_html.replace("\n", "<br>") + "</div>"
    plain = html.unescape(
        text_html.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", ""))
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, addr, to
    msg.set_content(plain)
    msg.add_alternative(body_html, subtype="html")
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
            s.login(addr, pwd)
            s.send_message(msg)
        return True
    except Exception as exc:
        log(f"[email] {exc}")
        return False


def write_files(payload: dict, data_dir: Path) -> None:
    """latest.json: Jarvis plagini va desktop oynasi shuni o'qiydi."""
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
