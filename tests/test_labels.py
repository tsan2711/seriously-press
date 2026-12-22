#!/usr/bin/env python3
"""Nhãn Mới / Cập nhật / Đã đọc (12-22) — chạy web/dedup.js thật bằng node. Giao kèo: tối đa 1 nhãn; đọc rồi thì giữ; tải lại không đổi nhãn."""
import subprocess, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent
JS = r"""
const D = require(process.argv[1]); let bad = 0;
const ck = (ok, m) => { console.log((ok ? 'OK  ' : 'FAIL ') + m); if (!ok) bad++; };
const H = 36e5, T0 = Date.parse('2026-12-20T03:00:00Z'), iso = t => new Date(t).toISOString().slice(0, 19) + 'Z';
const st = D.memStore(), G1 = iso(T0 - H), G2 = iso(T0 + 40 * H);
let v = D.visit(st, 'me', T0, G1);
const L = (a, s, v, now) => D.label(a, s ? D.find(s, a).entry : null, v, now);
const a = { id: 'a', sid: 'sa', rev: 1, since: G1, pub: iso(T0 - 2 * H), title: 'Unity phát hành bản vá bộ nhớ', url: 'https://x.vn/a' }, b = { id: 'b', sid: 'sb', rev: 1, since: iso(T0 - 72 * H), pub: iso(T0 - 72 * H), title: 'Lãi suất ngân hàng giảm quý tư', url: 'https://x.vn/b' };
ck(L(a, null, v, T0) === 'new' && L(b, null, v, T0) === 'old', 'lần đầu: trong 24 giờ = Mới, cũ hơn = không nhãn');
const seen = D.open(st, 'me'); let s = seen.load(); D.mark(s, a, false, T0); seen.save(s);
v = D.visit(st, 'me', T0 + 5 * 6e4, G1); ck(L(a, seen.load(), v, T0 + 5 * 6e4) === 'new', 'tải lại sau 5 phút: vẫn Mới');
s = seen.load(); D.mark(s, a, true, T0 + 6 * 6e4); seen.save(s);
ck(L(a, seen.load(), v, T0 + 6 * 6e4) === 'read', 'mở bài → Đã đọc');
const T1 = T0 + 48 * H; v = D.visit(st, 'me', T1, G2);
const c = { id: 'c', sid: 'sc', rev: 1, since: G2, pub: G2, title: 'Blender thêm công cụ vẽ cỏ', url: 'https://x.vn/c' };
ck(L(c, seen.load(), v, T1) === 'new', 'ghé lại: tin lấy sau lần trước = Mới');
ck(L(b, seen.load(), v, T1) === 'old' && L(a, seen.load(), v, T1) === 'read', 'ghé lại: tin cũ không nhãn, tin đã đọc giữ Đã đọc');
const a2 = Object.assign({}, a, { rev: 2, since: G2 });
ck(L(a2, seen.load(), v, T1) === 'update', 'tin đã đọc có bản mới → Cập nhật');
s = seen.load(); D.mark(s, a2, false, T1); seen.save(s); ck(L(a2, seen.load(), v, T1 + 1e3) === 'update', 'cuộn qua rồi tải lại: vẫn Cập nhật trong lần ghé này');
s = seen.load(); D.mark(s, a2, true, T1); seen.save(s); ck(L(a2, seen.load(), v, T1 + 2e3) === 'read', 'đọc bản mới → Đã đọc');
v = D.visit(st, 'me', T1 + H, G2); ck(L(c, seen.load(), v, T1 + H) === 'old', 'ghé lại mà chưa có số mới: không còn gì là Mới');
const it = [['o', 'old'], ['n', 'new'], ['r', 'read'], ['u', 'update']].map(([id, lab]) => ({ id, lab, pub: G2, since: G2, pts: 0, src: id })), o = D.order(it, T1);
ck(o.top.map(x => x.id).join() === 'u,n' && o.old.length === 2, 'thứ tự: Cập nhật → Mới | vạch ngăn | phần còn lại');
process.exit(bad ? 1 : 0);
"""
sys.exit(subprocess.run(['node', '-e', JS, str(R / 'web/dedup.js')]).returncode)
