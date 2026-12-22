#!/usr/bin/env python3
"""Trang công khai còn tươi không? Đọc issues.json bản live, so giờ số mới nhất. `--max-hours 30` · `--url <gốc>` · `--file <issues.json>`."""
import argparse, datetime, json, sys, time, urllib.request
U = datetime.timezone.utc

def newest(issues):
    """Giờ (UTC) của số mới nhất; ts không múi giờ = giờ máy CI = UTC."""
    ts = [datetime.datetime.fromisoformat(i["ts"].replace("Z", "+00:00")) for i in issues if i.get("ts")]
    return max((t if t.tzinfo else t.replace(tzinfo=U) for t in ts), default=None)

def main():
    p = argparse.ArgumentParser(); p.add_argument("--max-hours", type=float, default=30); p.add_argument("--file")
    p.add_argument("--url", default="https://tsan2711.github.io/seriously-press"); a = p.parse_args()
    try:
        raw = open(a.file, encoding="utf8").read() if a.file else urllib.request.urlopen(urllib.request.Request(f"{a.url}/issues.json?t={int(time.time())}", headers={"User-Agent": "press-fresh-check"}), timeout=30).read()
        d = json.loads(raw); t = newest(d["issues"] if isinstance(d, dict) else d)
    except Exception as e: print("FAIL check_live_fresh: không đọc được issues.json —", e); return 1
    if not t: print("FAIL check_live_fresh: issues.json không có số nào"); return 1
    h = (datetime.datetime.now(U) - t).total_seconds() / 3600
    print(f"{'OK' if h <= a.max_hours else 'FAIL'} check_live_fresh: số mới nhất {t:%d/%m %H:%M} UTC, {h:.1f} giờ trước (hạn {a.max_hours:g})")
    return 0 if h <= a.max_hours else 1

if __name__ == "__main__": sys.exit(main())
