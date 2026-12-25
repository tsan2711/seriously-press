"""Kho bản điểm tin theo NGÀY (Bi, 12-25): mỗi trang chỉ có tin của một ngày, lùi/tới bằng nút.
store/briefs/<ngày>.json = tin của đúng ngày đó. Ngày mới nhất ghi lại mỗi lượt fetch; ngày cũ đã có thì giữ nguyên, thiếu thì bù từ RSS (~30 ngày)."""
import json, os, re
PAGES = 30   # số ngày lùi được trên web; kho thì giữ hết
KEYS = ("id", "sid", "rev", "title", "url", "summary", "published", "day_only", "source", "source_id", "brief", "sec", "weight", "topics", "desks", "first_seen", "since", "img", "img_via", "img_credit")

def _dir(root): return f"{root}/store/briefs"
def path(root, day): return f"{_dir(root)}/{day}.json"
def days(root):
    return sorted(m[1] for f in (os.listdir(_dir(root)) if os.path.isdir(_dir(root)) else []) if (m := re.fullmatch(r"(\d{4}-\d\d-\d\d)\.json", f)))
def load(root, day): return json.load(open(path(root, day), encoding="utf8"))["articles"]

def slim(a):
    """Bản lưu kho: ảnh giữ URL gốc, vì public/img của CI dựng lại từ đầu mỗi lượt."""
    r = {k: a[k] for k in KEYS if a.get(k) not in (None, "", [])}
    if a.get("img_remote"): r["img"] = a["img_remote"]
    return r

def save(root, arts, latest=None):
    """Ghi theo ngày. Trả danh sách ngày vừa ghi. Chỉ ngày `latest` được ghi đè."""
    by, out = {}, []
    for a in arts: by.setdefault(a["brief"], []).append(a)
    os.makedirs(_dir(root), exist_ok=True)
    for d, xs in sorted(by.items()):
        p = path(root, d)
        if d != latest and os.path.exists(p): continue
        json.dump(dict(date=d, articles=[slim(a) for a in xs]), open(p + ".tmp", "w", encoding="utf8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p); out.append(d)
    return out

def name(day): return f"ngay-{day}.html"

if __name__ == "__main__":   # bù ảnh cho ngày cũ (chạy tay một lần): python3 daily.py [giây]
    import sys, ogimg
    R = os.path.dirname(os.path.abspath(__file__)); D = {d: load(R, d) for d in days(R)}; A = [a for xs in D.values() for a in xs]
    print("ảnh thêm / request:", ogimg.fill_images(A, R, len(A), budget=int(sys.argv[1]) if len(sys.argv) > 1 else 45))
    for d in D: save(R, D[d], d)
    print(f"{sum(bool(a.get('img')) for a in A)}/{len(A)} tin có ảnh")
