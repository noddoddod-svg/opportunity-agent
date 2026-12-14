"""
Desktop oyna: bugungi imkoniyatlarni ko'rsatadi (qo'shimcha kutubxona kerak emas).

Ishlatish:
    python desktop_notify.py                 # LATEST_URL yoki data/latest.json dan o'qiydi
    python desktop_notify.py --url https://raw.githubusercontent.com/<user>/<repo>/main/data/latest.json

Kompyuter yoqilganda avtomatik ochilishi uchun QOLLANMA.md'dagi "Desktop" bo'limiga qarang.
"""
import json
import os
import sys
import urllib.request
import webbrowser
from pathlib import Path

LOCAL = Path(__file__).resolve().parent / "data" / "latest.json"
URL = os.environ.get("LATEST_URL", "")


def load(url: str = ""):
    url = url or URL
    if url:
        req = urllib.request.Request(url)
        token = os.environ.get("GITHUB_TOKEN", "")
        if token:  # maxfiy (private) repo uchun
            req.add_header("Authorization", f"token {token}")
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:
            print("Internetdan o'qib bo'lmadi:", exc, file=sys.stderr)
    if LOCAL.exists():
        return json.loads(LOCAL.read_text(encoding="utf-8"))
    return None


def show(data) -> None:
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Bugungi imkoniyatlar")
    root.geometry("760x560")
    items = (data or {}).get("items", [])
    head = f"{(data or {}).get('date', '')} · {len(items)} ta imkoniyat" if data else "Ma'lumot topilmadi"
    ttk.Label(root, text=head, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=12, pady=8)

    canvas = tk.Canvas(root, highlightthickness=0)
    bar = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
    frame = ttk.Frame(canvas)
    frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=frame, anchor="nw", width=720)
    canvas.configure(yscrollcommand=bar.set)
    canvas.pack(side="left", fill="both", expand=True, padx=(12, 0))
    bar.pack(side="right", fill="y")

    for it in items:
        box = ttk.LabelFrame(frame, text=it.get("title", ""))
        box.pack(fill="x", pady=6, padx=2)
        lines = [
            f"Muddat: {it.get('deadline')}  |  {it.get('funding')}",
            f"Talablar: {it.get('requirements')}",
            f"{it.get('why') or ''}",
        ]
        ttk.Label(box, text="\n".join(lines), wraplength=690, justify="left").pack(anchor="w", padx=8, pady=4)
        ttk.Button(box, text="Sahifani ochish",
                   command=lambda u=it.get("url"): webbrowser.open(u)).pack(anchor="e", padx=8, pady=4)
    if data and data.get("health"):
        ttk.Label(frame, text=data["health"], foreground="gray").pack(anchor="w", pady=8)
    root.mainloop()


if __name__ == "__main__":
    arg_url = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else ""
    show(load(arg_url))
