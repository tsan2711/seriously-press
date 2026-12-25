#!/usr/bin/env python3
"""Nguồn chính Talking Fingers (briefing.py): tách bài, bỏ mục nhắc lại/tổng kết tuần, giới hạn trích, tin chính, trang chủ + ghi công. Không mạng."""
import pathlib, sys, html
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R))
import briefing as B, daily, fresh, press, tempfile
def li(d, t, u="https://a.example/x"): return f'<li><p>[{d}] {t} (<a href="{u}">official</a>, <a href="https://b.example/y">source</a>)</p></li>'
def item(day, title, body, slug=None): return f'<item><title>AI News Briefing — {title}</title><link>https://talkingfingers.net/news/{slug or day}/</link><content:encoded>{html.escape(body)}</content:encoded></item>'
long = "Acme ships <strong>Rocket</strong>’s new engine, " + "with many extra words, " * 12 + "at last. " + "Second sentence goes on. " * 40
raw = '<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>' + item("2026-01-10", "Beta fixes Gadget hole",
    "<h2>Model releases</h2><ul>" + li("2026-01-09", long) + li("2026-01-09", "No link here").replace("<a href", "<a data-x") + "</ul><h2>MCP</h2><ul>" + li("2026-01-10", "Beta fixes Gadget hole. Update now.", "https://www.beta.example/p?a=1&amp;b=2") + "</ul><h2>Watch list</h2><ul>" + li("2026-01-09", "Old thing.") + "</ul>") \
  + item("2026-01-09", "Older", "<h2>New unknown section</h2><ul>" + li("2026-01-08", "Older story.") + "</ul>") + item("2026-01-10", "Week", "<h2>Model releases</h2><ul>" + li("2026-01-09", "Weekly.") + "</ul>", "weekly-2026-01-10") \
  + item("2026-01-02", "Too old", "<h2>MCP</h2><ul>" + li("2026-01-01", "Too old.") + "</ul>") + "</channel></rss>"
a = B.parse(raw, "2026-01-10"); t = {x["title"][:10]: x for x in a}; g = t.get("Beta fixes", {}); r = t.get("Acme ships", {}); o = t.get("Older stor", {})
T = tempfile.mkdtemp(); k = [dict(x, id=x["title"][:5], topics=[], desks=["ai"]) for x in a]; w1 = daily.save(T, k, "2026-01-10"); w2 = daily.save(T, [dict(x, title="Đổi") for x in k], "2026-01-10")
d10, d09 = daily.load(T, "2026-01-10"), daily.load(T, "2026-01-09")
import gzip, urllib.error, io
calls = []
def flaky(req, timeout=0):
    calls.append(1)
    if len(calls) == 1: raise urllib.error.HTTPError("u", 503, "tạm", {}, None)
    x = io.BytesIO(gzip.compress(b"<rss/>")); x.headers = {}; return x
_o, _s = press.urllib.request.urlopen, press.time.sleep; press.urllib.request.urlopen, press.time.sleep = flaky, lambda n: None
try: net = press.http_meta("https://x.example/")[0]
finally: press.urllib.request.urlopen, press.time.sleep = _o, _s
bad = 0
for ok, m in ((net == b"<rss/>" and len(calls) == 2, "tải: 503 thử lại một lần, gzip không xin vẫn đọc được"), (w1 == ["2026-01-09", "2026-01-10"] and {x["brief"] for x in d10} == {"2026-01-10"} and {x["brief"] for x in d09} == {"2026-01-09"}, "kho: mỗi ngày một tệp, không lẫn ngày"), (w2 == ["2026-01-10"] and d09[0]["title"] != "Đổi", "kho: ngày cũ giữ nguyên, chỉ ghi lại ngày mới nhất"),
    (len(a) == 3, f"3 bài (bỏ Watch list, tổng kết tuần, bài không link, bản quá {B.KEEP_DAYS} ngày): {len(a)}"),
    (g.get("weight") == 999 and r.get("weight") != 999, "tin lên tít của bản tin = tin chính"), (g.get("url") == "https://www.beta.example/p?a=1&b=2" and g.get("source") == "beta.example", "link + tên miền là nguồn gốc"),
    (r.get("title", "").startswith("Acme ships Rocket’s new engine") and r["title"].endswith("…") and len(r["title"]) <= B.TITLE_MAX + 1, "tiêu đề cắt có …"), (all(len(x["summary"]) <= B.SUM_MAX + 1 for x in a), f"trích ≤{B.SUM_MAX} ký tự"),
    ("first_seen" not in g and o.get("first_seen", "").startswith("2026-01-09"), "bản tin hôm trước không giả làm tin mới"), (o.get("sec") == "study", "mục lạ vẫn có nhóm"), (B.parse(raw, "2026-02-10") == [], "nguồn ngừng quá 3 ngày → rỗng, trang chủ về cách cũ"),
    (len(press.fresh_only([dict(title=str(i), status="repeat", **({"brief": "x"} if i < 9 else {})) for i in range(12)])) == 9, "tin bản điểm tin không bị lọc lặp")):
    print(("OK  " if ok else "FAIL ") + m); bad += not ok
sys.exit(bool(bad))
