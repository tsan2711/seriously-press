"""Nguồn chính của trang chủ: bản điểm tin hằng ngày Talking Fingers (https://talkingfingers.net/news.xml).
Mỗi gạch đầu dòng trong bản tin → một bài: tiêu đề = câu đầu, trích ≤220 ký tự, link = NGUỒN GỐC đầu tiên. Không chép nguyên văn cả bài của họ;
trang luôn ghi công + link về bản tin. Bỏ 'Watch list' (nhắc lại tin cũ) và bản tổng kết tuần."""
import datetime as dt, html, re, urllib.parse
import xml.etree.ElementTree as ET
SID, NAME, HOME = "talkingfingers", "Talking Fingers", "https://talkingfingers.net/"
KEEP_DAYS, SUM_MAX, TITLE_MAX = 3, 220, 130
# mục của họ → (nhóm màu, tên hiện trên trang)
GROUPS = {"model": "Mô hình mới", "agent": "Agent & lập trình", "infra": "Hạ tầng & chi phí", "policy": "Chính sách", "study": "Nghiên cứu & kinh nghiệm"}
SECTIONS = {"model releases": "model", "experimental models": "model", "coding agents": "agent", "mcp": "agent", "agent frameworks & platforms": "agent", "ai-assisted sdlc": "agent",
            "self-hosting & compute": "infra", "ai cost tracking & telemetry": "infra", "regulation & policy": "policy",
            "practice & craft": "study", "research worth reading": "study", "teaching & learning": "study"}
SKIP = {"watch list", "still watching", "themes", "by area", "biggest stories"}

def _text(s):
    s = re.sub(r"</?(?:strong|em|code|b|i|a)\b[^>]*>", "", s)   # thẻ trong dòng: bỏ, không chèn khoảng trắng
    return re.sub(r"\s+([.,;:])", r"\1", re.sub(r"\s+", " ", html.unescape(html.unescape(re.sub(r"<[^>]+>", " ", s))))).strip()

def headline(first):
    """Câu đầu → tiêu đề ≤ TITLE_MAX. Phải cắt thì cắt ở dấu ngắt câu và để '…' cho biết còn vế sau.
    Có phẩy sớm ('Acme, maker of X, released Y') → lấy dấu ngắt cuối, kẻo mất động từ."""
    t = first.rstrip(".")
    if len(t) <= TITLE_MAX: return t
    cut = [m.start() for m in re.finditer(r"[,;:](?= )", t) if 40 <= m.start() <= TITLE_MAX]
    return (t[:cut[-1 if "," in t[:40] else 0]] if cut else t[:TITLE_MAX].rsplit(" ", 1)[0]) + "…"

def _words(s): return set(re.findall(r"[a-z0-9.\-]{3,}", s.lower()))

def parse(raw, today, feed=None):
    """raw = news.xml, today = 'YYYY-MM-DD' → [bài] của các bản tin trong KEEP_DAYS ngày gần nhất."""
    limit = (dt.date.fromisoformat(today) - dt.timedelta(days=KEEP_DAYS - 1)).isoformat(); out, days = [], []
    for it in ET.fromstring(raw).iter("item"):
        link = (it.findtext("link") or "").strip(); m = re.search(r"/news/(\d{4}-\d\d-\d\d)/?$", link)
        if not m or not limit <= m[1] <= today: continue
        day = m[1]; days.append(day); lead = _words((it.findtext("title") or "").split("—", 1)[-1]); body = it.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or ""
        parts = re.split(r"<h2[^>]*>(.*?)</h2>", body, flags=re.S); rows = []
        for sec, block in zip(parts[1::2], parts[2::2]):
            sec = _text(sec)
            if sec.lower() in SKIP: continue
            for k, li in enumerate(re.findall(r"<li>(.*?)</li>", block, re.S)):
                urls = [html.unescape(u) for u in re.findall(r'href="(https://[^"]+)"', li)]
                if not urls: continue   # không có nguồn gốc thì không lên trang
                txt = _text(re.sub(r"\((?:\s*<a [^>]*>.*?</a>\s*,?)+\s*\)", "", li, flags=re.S)); d = re.match(r"\[(\d{4}-\d\d-\d\d)\]\s*", txt)
                txt = txt[d.end():] if d else txt; s = re.split(r"(?<=[.!?])\s+(?=[A-Z“\"'0-9])", txt, maxsplit=1); title = headline(s[0])
                ex = (s[0] + " " if title.endswith("…") else "") + (s[1] if len(s) > 1 else "")
                if len(ex) > SUM_MAX: ex = ex[:SUM_MAX].rsplit(" ", 1)[0].rstrip(",;:.") + "…"
                rows.append(dict(title=title, url=urls[0], summary=ex.strip(), published=(d[1] if d and d[1] <= today else day) + "T00:00:00Z", day_only=True,
                                 source=urllib.parse.urlsplit(urls[0]).netloc.removeprefix("www."), source_id=SID, img="", brief=day, sec=SECTIONS.get(sec.lower(), "study"),
                                 weight=60 if k == 0 else 5, _w=_words(txt[:400])))
        if rows: max(rows, key=lambda r: len(lead & r["_w"]))["weight"] = 999   # tin họ đưa lên tít của bản tin = tin chính
        out += rows
    for r in out:
        r.pop("_w")
        if r["brief"] != max(days): r["first_seen"] = r["brief"] + "T01:00:00Z"   # bản tin hôm trước: không giả làm tin mới của hôm nay
    return out
