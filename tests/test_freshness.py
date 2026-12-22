#!/usr/bin/env python3
"""Độ mới (12-22): mọi kiểu ngày nguồn về ISO UTC; since = lần đầu thấy, đổi khi tin có bản mới."""
import sys, pathlib, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import fresh
bad = 0
def ck(ok, m):
    global bad; print(('OK  ' if ok else 'FAIL ') + m); bad += not ok
WANT = '2026-12-22T04:16:18Z'
for raw in ('Tue, 22 Dec 2026 04:16:18 GMT', 'Tue, 22 Dec 2026 11:16:18 +0700', '2026-12-22T04:16:18Z', '2026-12-22T11:16:18+07:00', '2026-12-22T04:16:18.500Z'):
    ck(fresh.norm(raw) == WANT, f'norm {raw!r} → {fresh.norm(raw)}')
for raw in ('', None, 'hôm qua', 'not a date'):
    ck(not fresh.norm(raw), f'norm {raw!r} → rỗng, không bịa giờ')
now = fresh.parse(WANT)
A = lambda **k: dict({'id': 'x', 'source': 's', 'published': '', 'points': 0}, **k)
new, old = A(published=WANT), A(published='2026-12-19T04:16:18Z')
ck(fresh.score(new, now) > fresh.score(old, now), 'cùng điểm: tin mới xếp trên tin 3 ngày trước')
xs = [A(id=str(i), source='a') for i in range(4)] + [A(id=str(i + 4), source='b') for i in range(2)]
sp = fresh.spread(xs); r = [a['source'] for a in sp]
ck(sorted(a['id'] for a in sp) == [str(i) for i in range(6)] and not any(r[i] == r[i + 1] == r[i + 2] == 'a' and 'b' in r[i + 2:] for i in range(4)), f'không quá 2 bài liền cùng nguồn khi còn nguồn khác: {r}')
sys.exit(bool(bad))
