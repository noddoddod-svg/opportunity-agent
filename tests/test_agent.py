"""Ishga tushirish:  python -m pytest -q   (yoki)   python tests/test_agent.py"""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from opportunity_agent import config, llm, notify, pipeline, scoring, sources  # noqa: E402


def test_scoring_filters():
    ok = {"title": "PhD position in aeroelasticity", "snippet": "Fully funded doctoral studentship"}
    flutter_app = {"title": "Flutter developer internship", "snippet": "mobile app"}
    unrelated = {"title": "PhD in medieval history", "snippet": "doctoral position"}
    no_type = {"title": "Aeroelasticity textbook review", "snippet": "a nice book"}
    assert scoring.score(ok) > 5
    assert scoring.score(flutter_app) == 0
    assert scoring.score(unrelated) == 0
    assert scoring.score(no_type) == 0


def test_url_dedupe():
    a = scoring.url_id("https://www.Example.com/a/?utm=1")
    b = scoring.url_id("https://example.com/a")
    assert a == b


def test_json_parse_variants():
    assert llm._parse('```json\n[{"id":"1"}]\n```') == [{"id": "1"}]
    assert llm._parse('Mana: [{"id":"2"}] tamom') == [{"id": "2"}]
    assert llm._parse('{"items":[{"id":"3"}]}') == [{"id": "3"}]
    assert llm._parse("yo'q") is None


def test_queries_rotate():
    q1 = sources.build_queries(date(2027, 1, 1))
    q2 = sources.build_queries(date(2027, 1, 2))
    assert len(q1) == config.SEARCHES_PER_DAY and q1 != q2


def _fake_world(monkeypatch_targets, tomorrow, yesterday):
    feed = [
        {"title": "PhD position in aeroelasticity", "url": "https://u.edu/1",
         "snippet": "doctoral studentship flutter", "source": "t"},
        {"title": "Summer school on digital twins for aerospace", "url": "https://u.edu/2",
         "snippet": "summer school digital twin", "source": "t"},
        {"title": "Expired internship in vibration", "url": "https://u.edu/3",
         "snippet": "internship vibration", "source": "t"},
        {"title": "Flutter developer internship", "url": "https://u.edu/4",
         "snippet": "mobile", "source": "t"},
    ]

    def fake_analyze(batch, today, log):
        out = []
        for it in batch:
            if "Expired" in it["title"]:
                out.append({"id": it["id"], "relevance": 9, "kind": "research_internship",
                            "title": it["title"], "deadline": yesterday})
            elif "PhD" in it["title"]:
                out.append({"id": it["id"], "relevance": 9, "kind": "phd", "title": it["title"],
                            "org": "TU Test", "country": "Germany", "deadline": tomorrow,
                            "funding": "To'liq", "requirements": "Magistr", "why": "Mos <b>"})
            else:
                out.append({"id": it["id"], "relevance": 3, "kind": "other", "title": it["title"]})
        return out, "Gemini"

    return feed, fake_analyze


def test_full_pipeline_offline(monkeypatch=None):
    import os
    for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GMAIL_ADDRESS", "GMAIL_APP_PASSWORD"):
        os.environ.pop(k, None)
    today = pipeline.today_local()
    feed, fake = _fake_world(None, (today + timedelta(days=30)).isoformat(),
                             (today - timedelta(days=1)).isoformat())
    orig = (sources.fetch_feeds, sources.fetch_search, sources.page_text, llm.analyze)
    sources.fetch_feeds = lambda log: (feed, ["RSS 1/1"])
    sources.fetch_search = lambda t, log: ([], ["qidiruv 0/0"])
    sources.page_text = lambda url: ""
    llm.analyze = fake
    try:
        with tempfile.TemporaryDirectory() as d:
            rc = pipeline.run(dry=False, data_dir=Path(d))
            assert rc == 0
            data = json.loads((Path(d) / "latest.json").read_text(encoding="utf-8"))
            titles = [i["title"] for i in data["items"]]
            assert titles == ["PhD position in aeroelasticity"], titles   # muddati o'tgan va past baho chiqib ketdi
            assert (Path(d) / "seen.json").exists()
            # ikkinchi kun: hech narsa qaytarilmasligi kerak
            pipeline.run(dry=False, data_dir=Path(d))
            data2 = json.loads((Path(d) / "latest.json").read_text(encoding="utf-8"))
            assert data2["count"] == 0
    finally:
        sources.fetch_feeds, sources.fetch_search, sources.page_text, llm.analyze = orig


def test_html_escaping_and_split():
    it = {"title": "A & B <script>", "url": "https://x.y/?a=1&b=2", "kind": "phd",
          "deadline": "2027-01-01", "funding": "x", "requirements": "y", "why": "z"}
    h = notify.build_digest_html([it], "01.01.2027", "Manbalar: ok")
    assert "<script>" not in h and "&amp;" in h


def test_ai_fallback_without_keys():
    import os
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.pop("GROQ_API_KEY", None)
    cands = [{"id": "a", "title": "PhD aeroelasticity", "url": "https://z/1", "snippet": "s", "score": 9}]
    res, name = pipeline.analyze_candidates(cands, date.today())
    assert name == "AI'siz" and res[0]["relevance"] == 9


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
