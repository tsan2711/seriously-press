#!/usr/bin/env python3
"""Thứ tự trang chủ (12-22): máy chủ (fresh.py) và trình duyệt (dedup.js) ra CÙNG thứ tự trên dữ liệu mẫu cố định."""
import json, pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R))
import fresh
arts = json.load(open(R / 'tests/fixtures/sim_day.json', encoding='utf8'))['articles']
now = max(filter(None, (fresh.parse(a.get('published') or '') for a in arts)))
for i, a in enumerate(arts):
    a['published'] = fresh.norm(a.get('published') or ''); a['_i'] = i; a.setdefault('since', fresh.iso(now))
py = [a['_i'] for a in fresh.spread(sorted(arts, key=lambda a: -fresh.score(a, now)))]
rows = [{'i': a['_i'], 'lab': 'new', 'pub': a['published'], 'since': a['since'], 'pts': a.get('points') or 0, 'src': a['source']} for a in arts]
js = json.loads(subprocess.run(['node', '-e', "const D=require(process.argv[1]),x=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(D.order(x.r,x.n).top.map(a=>a.i)))", str(R / 'web/dedup.js')],
    input=json.dumps({'r': rows, 'n': now.timestamp() * 1000}), capture_output=True, text=True, check=True).stdout)
# ô nổi bật: cùng luật hai bên, bắt đầu bằng tin có ảnh, đủ ban trước khi lặp ban
by = {a['_i']: a for a in arts}; ord_ = [by[i] for i in py]; desk = lambda a: a['desks'][0]; img = lambda a: a['_i'] % 3 == 1
hp, hn = fresh.highlights(ord_, desk, img); hp = [a['_i'] for a in hp]
hj = json.loads(subprocess.run(['node', '-e', "const D=require(process.argv[1]),x=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(D.highlights(x).map(a=>a.i)))", str(R / 'web/dedup.js')],
    input=json.dumps([{'i': a['_i'], 'desk': desk(a), 'img': img(a), 'title': a['title']} for a in ord_]), capture_output=True, text=True, check=True).stdout)
nd = len({desk(a) for a in arts}); hd = {desk(by[i]) for i in hj}
import tomllib
T = tomllib.load(open(R / 'config/topics.toml', 'rb'))['topic']; D = lambda t, s='': (fresh.hn_desks({'title': t, 'summary': s}, T)[1] or [''])[0]
hnok = [D('Opus 5.6 and Sonnet 5.6'), D('Claude sabotaged latest Strata release?'), D('An Update from the GameMaker Team', 'game engine'), D("Finding a zero-day RCE in Zoom's custom video codec"), D('HSBC blocks customers from linking AI tools')]
weak = [a['title'] for a in fresh.highlights([{'title': 'v2.1.355'}, {'title': 'Tin thật'}], lambda a: 'ai', lambda a: True)[0]]
src = {a['_i']: a['source'] for a in arts}
runs = [k for k in range(len(py) - 2) if src[py[k]] == src[py[k + 1]] == src[py[k + 2]] and any(src[x] != src[py[k]] for x in py[k + 2:])]
bad = 0
for ok, m in ((len(arts) >= 20, f'{len(arts)} bài mẫu'), (py == js, 'Python và JS cùng thứ tự' + ('' if py == js else f'\n  py {py[:12]}\n  js {js[:12]}')), (hp[:hn] == hj and len(hj) == 5 and sorted(hp) == sorted(py), f'ô nổi bật Python = JS {hj}'), (len(hd) == min(5, nd), f'ô nổi bật phủ {len(hd)}/{nd} ban'), (hnok == ['ai', 'ai', 'gamedev', '', 'ai'], f'tin HN xếp ban theo nội dung {hnok}'), (weak == ['Tin thật', 'v2.1.355'], 'số phiên bản không làm ô nổi bật'), (fresh.highlights([], desk, img) == ([], 0), 'không có bài thì không có ô'), (not runs, 'không quá 2 bài liền cùng nguồn')):
    print(('OK  ' if ok else 'FAIL ') + m); bad += not ok
sys.exit(bool(bad))
