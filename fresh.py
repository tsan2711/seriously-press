"""Độ mới của tin: MỘT kiểu giờ (ISO UTC, đuôi Z), giờ thấy lần đầu và công thức thứ tự.
Công thức nhãn/tuổi/thứ tự phía trình duyệt nằm ở web/dedup.js — sửa `score` phải sửa cả hai (tests/test_home_order.py so khớp)."""
import datetime as dt, email.utils, math, re
U = dt.timezone.utc
VN = dt.timezone(dt.timedelta(hours=7))

def iso(t): return t.astimezone(U).strftime("%Y-%m-%dT%H:%M:%SZ")
def now_iso(): return iso(dt.datetime.now(U))

def parse(s):
    """Chuỗi giờ bất kỳ nguồn nào (ISO, RFC 822, epoch) → datetime UTC, hoặc None. Không ghi múi giờ = UTC."""
    s = str(s or "").strip()
    if not s: return None
    try:
        if re.fullmatch(r"\d{9,11}(\.\d+)?", s): return dt.datetime.fromtimestamp(float(s), U)
        if re.match(r"\d{4}-\d\d-\d\d", s): t = dt.datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", s.replace("Z", "+00:00").replace("z", "+00:00")))
        else: t = email.utils.parsedate_to_datetime(s)
        return (t if t.tzinfo else t.replace(tzinfo=U)).astimezone(U)
    except (ValueError, TypeError, OverflowError, OSError, IndexError): return None

def norm(s, now=None):
    """→ '2026-12-22T05:41:00Z' hoặc '' (thiếu / không đọc được / ở tương lai quá 36 giờ)."""
    t = parse(s)
    if not t or t.year < 2000 or t > (now or dt.datetime.now(U)) + dt.timedelta(hours=36): return ""
    return iso(t)

def prepare(days):
    """days = payload store/ theo ngày tăng dần. Chuẩn hoá giờ tại chỗ; gắn `first_seen` (lần đầu lấy được) và `since`
    (giờ có bản đang thấy: tin mới = first_seen, tin cập nhật = lúc rev lên). Số cũ chưa lưu hai trường này → lấy giờ dựng số."""
    first, rev = {}, {}
    for d in days:
        g = norm(d.get("generated")) or norm(d.get("date")); d["generated"] = g
        for a in d.get("articles", []):
            a["published"] = norm(a.get("published")); k = a.get("sid") or a["id"]; r = a.get("rev") or 0
            first[k] = min(first.get(k) or "9", a.get("first_seen") or g)
            if (k, r) not in rev: rev[k, r] = (a.get("since") or g) if r else first[k]
            a["first_seen"], a["since"] = first[k], rev[k, r]
    return days

def stamp(arts, days, now):
    """Lúc fetch: giữ first_seen/since đã có của cùng tin (chạy lại trong ngày không làm tin cũ thành mới)."""
    prepare(days); old = {}
    for d in days:
        for a in d.get("articles", []): old[a.get("sid") or a["id"], a.get("rev") or 0] = a["since"]; old.setdefault(a.get("sid") or a["id"], a["first_seen"])
    for a in arts:
        k, r = a.get("sid") or a["id"], a.get("rev") or 0
        a["published"] = norm(a.get("published")); a["first_seen"] = old.get(k) or a.get("first_seen") or now; a["since"] = old.get((k, r)) or (now if r else a["first_seen"])
    return arts

def day_vn(s):
    t = parse(s); return t.astimezone(VN).date() if t else None

def score(a, now):
    """Tươi (nửa đời ~17 giờ) + độ nổi có trần. Không ngày đăng → tính theo giờ thấy lần đầu, trừ nhẹ."""
    t = parse(a.get("published")); known = bool(t); t = t or parse(a.get("first_seen")) or now
    h = max(0.0, (now - t).total_seconds() / 3600)
    return math.exp(-h / 24) - (0 if known else .15) + .6 * min(1, math.log10(1 + max(0, a.get("weight") or a.get("points") or 0)) / 3)

AI_WORD = re.compile(r"\b(AI|LLMs?|AGI|Opus|Sonnet|chatbots?|neural)\b")
def hn_desks(a, topics):
    """Ban của tin Hacker News theo NỘI DUNG, không theo câu tìm kiếm bắt được nó ('marketing' từng gồm cả 'Opus 5.6').
    Từ khoá chủ đề trong tiêu đề → trong tóm tắt → chữ AI trong tiêu đề → [] (tin chung, không thuộc ban nào)."""
    for text in (a["title"], a.get("summary") or ""):
        low = text.lower()
        n = {t: sum(bool(re.search(r"(?<![a-z0-9])" + re.escape(k.lower()), low)) for k in v.get("kw", [])) for t, v in topics.items()}
        tl = sorted((t for t in n if n[t]), key=lambda t: -n[t])[:3]
        if tl: return tl, list(dict.fromkeys(d for t in tl for d in topics[t]["desks"]))
        if AI_WORD.search(a["title"]): return [], ["ai"]
    return [], []

WEAK = re.compile(r"v?\d[\w.\-]*")   # tiêu đề chỉ là số phiên bản ("v2.1.355"): không đủ nghĩa để làm ô nổi bật
def highlights(items, desk, img, n=5):
    """→ (danh sách đã đưa ô nổi bật lên đầu, số ô). Ô 1 = tin có ảnh trong 4 tin đầu; các ô sau: mỗi ban khác một tin, thiếu thì lấy tiếp theo thứ tự.
    Cùng luật với highlights() trong web/dedup.js."""
    items = list(items); pool = [x for x in items if not WEAK.fullmatch(x["title"])] or items
    if not pool: return [], 0
    top = [next((x for x in pool[:4] if img(x)), pool[0])]
    for new_desk in (True, False):
        for x in pool:
            if len(top) < n and x not in top and (not new_desk or desk(x) not in map(desk, top)): top.append(x)
    return top + [x for x in items if x not in top], len(top)

def spread(items, src=lambda a: a["source"], run=2):
    """Giữ thứ tự, nhưng không quá `run` bài liền nhau cùng nguồn (khi còn nguồn khác)."""
    pool, out = list(items), []
    while pool:
        last = [src(x) for x in out[-run:]]
        i = next((i for i, x in enumerate(pool) if len(last) < run or any(v != src(x) for v in last)), 0)
        out.append(pool.pop(i))
    return out
