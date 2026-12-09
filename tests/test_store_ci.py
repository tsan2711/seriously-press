#!/usr/bin/env python3
"""Kiểm lưu trữ store/ trên CI: redact PII, check_publish --files, kb.seed_from_store, publish_sync giữ store/ của CI, workflow press.yml."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, SITE)
import press, kb as KB

ok = []
def chk(name, cond): ok.append((name, bool(cond)))

# 1) redact_pii + check_publish --files
dirty = {
    'date': '2026-12-09',
    'articles': [{'title': 'News', 'summary': 'Contact dev' + '@' + 'gmail.com or check ' + '/Users' + '/bob/a.txt'}],
    'errors': ['secret' + '="abcdef123456"'],
}
clean = press.redact_pii(dirty)
with tempfile.TemporaryDirectory(prefix='press-ci-test-') as tmp:
    p_dirty = os.path.join(tmp, 'dirty.json')
    p_clean = os.path.join(tmp, 'clean.json')
    json.dump(dirty, open(p_dirty, 'w', encoding='utf8'))
    json.dump(clean, open(p_clean, 'w', encoding='utf8'))
    r_dirty = subprocess.run([sys.executable, f'{HERE}/check_publish.py', '--files', p_dirty], capture_output=True, text=True)
    r_clean = subprocess.run([sys.executable, f'{HERE}/check_publish.py', '--files', p_clean], capture_output=True, text=True)
    chk('check_publish --files chặn file có email/PII', r_dirty.returncode != 0)
    chk('redact_pii làm sạch bài bên thứ ba qua check_publish --files', r_clean.returncode == 0 and '[email]' in clean['articles'][0]['summary'] and '[path]' in clean['articles'][0]['summary'])

# 2) kb.seed_from_store khi KB trống (giả lập CI không có knowledge/kb/)
with tempfile.TemporaryDirectory(prefix='press-kb-seed-') as tmp:
    day1 = {'date': '2026-12-08', 'articles': [{'title': 'Godot 4.6 beta ships new renderer', 'url': 'https://example.org/g46', 'source': 'Godot', 'summary': '', 'topics': ['godot']}]}
    json.dump(day1, open(os.path.join(tmp, '2026-12-08.json'), 'w', encoding='utf8'))
    kbs = {'stories': {}, 'sources': {}}
    n_seed = KB.seed_from_store(kbs, '2026-12-09', store_dir=tmp)
    day2 = [{'title': 'Godot 4.6 beta ships new renderer', 'url': 'https://example.org/g46', 'source': 'Godot', 'summary': '', 'topics': ['godot']}]
    dstat = KB.ingest(kbs, day2, '2026-12-09')
    chk('seed_from_store nạp ngày trước từ store/ khi KB trống → dedup nhận repeat', n_seed == 1 and dstat['repeat'] == 1 and dstat['new'] == 0)

# 3) publish_sync.sh giữ store/<ngày>.json + store/feeds.json do CI ghi, vẫn xoá file cũ ngoài store/
with tempfile.TemporaryDirectory(prefix='press-sync-test-') as tmp:
    bare = os.path.join(tmp, 'remote.git')
    seed = os.path.join(tmp, 'seed')
    subprocess.check_call(['git', 'init', '--bare', '-q', bare])
    subprocess.check_call(['git', 'clone', '-q', bare, seed])
    os.makedirs(os.path.join(seed, 'store'), exist_ok=True)
    ci_issue = '{"date":"2026-12-09","articles":[]}'
    ci_feeds = '{"https://ci.example/feed":{"etag":"\\"ci-fresh\\"","lm":""}}'
    open(os.path.join(seed, 'store', '2026-12-09.json'), 'w', encoding='utf8').write(ci_issue)
    open(os.path.join(seed, 'store', 'feeds.json'), 'w', encoding='utf8').write(ci_feeds)
    open(os.path.join(seed, 'obsolete.txt'), 'w', encoding='utf8').write('x')
    subprocess.check_call(['git', '-C', seed, 'add', '-A'])
    subprocess.check_call(['git', '-C', seed, '-c', 'user.name=ci', '-c', 'user.email=ci@example.org', 'commit', '-qm', 'ci seed'])
    subprocess.check_call(['git', '-C', seed, 'push', '-q', 'origin', 'HEAD:main'])
    subprocess.check_call(['git', '--git-dir', bare, 'symbolic-ref', 'HEAD', 'refs/heads/main'])
    env = {**os.environ, 'PRESS_PUB_REPO': bare, 'TMPDIR': tmp}
    r_sync = subprocess.run(['sh', f'{SITE}/publish_sync.sh'], env=env, capture_output=True, text=True)
    chk_dir = os.path.join(tmp, 'verify')
    subprocess.check_call(['git', 'clone', '-q', bare, chk_dir])
    has_ci_issue = os.path.isfile(os.path.join(chk_dir, 'store', '2026-12-09.json')) and open(os.path.join(chk_dir, 'store', '2026-12-09.json')).read() == ci_issue
    kept_ci_feeds = open(os.path.join(chk_dir, 'store', 'feeds.json')).read() == ci_feeds
    deleted_obsolete = not os.path.exists(os.path.join(chk_dir, 'obsolete.txt'))
    copied_local_seed = os.path.isfile(os.path.join(chk_dir, 'store', '2026-11-25.json'))
    chk('publish_sync.sh chạy sạch với repo đích', r_sync.returncode == 0)
    chk('publish_sync.sh giữ nguyên store/<ngày>.json và feeds.json của CI', has_ci_issue and kept_ci_feeds)
    chk('publish_sync.sh vẫn xoá file cũ ngoài store/ và chép store/ chưa có', deleted_obsolete and copied_local_seed)

# 4) workflow press.yml
yml = open(f'{SITE}/.github/workflows/press.yml', encoding='utf8').read()
chk('press.yml có contents: write + check_publish --files + commit store/',
    'contents: write' in yml and 'check_publish.py --files' in yml and 'PRESS_DAY' in yml and '--rebase --autostash' in yml)

for name, v in ok: print(('OK   ' if v else 'FAIL ') + name)
sys.exit(0 if all(v for _, v in ok) else 1)
