"""Đo bằng trình duyệt (máy có Playwright, không chạy ở CI): ~/.venvs/shot/bin/python tests/check_home_top.py [ảnh-ra]
Trang chủ 390×844: bài đầu y ≤ 200, ≥2 bài trọn trong màn đầu (ô nổi bật lớn), 1440×900: ≥3 ô nổi bật có màu, không tràn ngang, không lỗi JS; mọi chữ tương phản ≥ 4,5 (sáng + tối)."""
import sys, pathlib, subprocess, time
from playwright.sync_api import sync_playwright
P = pathlib.Path(__file__).resolve().parent.parent / 'public'; out = sys.argv[1] if len(sys.argv) > 1 else ''
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8796', '-d', str(P)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.7)
CON = """()=>{const rgb=s=>(s.match(/[\\d.]+/g)||[]).map(Number),L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
const bad=new Set();const w=document.createTreeWalker(document.body,4);while(w.nextNode()){const t=w.currentNode;if(!t.nodeValue.trim())continue;const e=t.parentElement,cs=getComputedStyle(e);if(!e.offsetParent||e.closest('.vh,.skip,template,svg,script,style,.photo-svg')||cs.visibility=='hidden')continue;
let b=e,bg=null;while(b){const c=rgb(getComputedStyle(b).backgroundColor);if(c.length&&(c.length<4||c[3]>.9)){bg=c;break}b=b.parentElement}if(!bg)continue;const a=L(rgb(cs.color)),z=L(bg),r=(Math.max(a,z)+.05)/(Math.min(a,z)+.05);if(r<4.5)bad.add((e.className||e.tagName)+' '+r.toFixed(1)+' “'+t.nodeValue.trim().slice(0,24)+'”')}return [...bad].slice(0,6)}"""
bad = []
def ck(ok, m): print(('OK   ' if ok else 'FAIL ') + m); ok or bad.append(m)
try:
    with sync_playwright() as p:
        b = p.webkit.launch()
        for sc in ('light', 'dark'):
            c = b.new_context(viewport=dict(width=390, height=844), color_scheme=sc, reduced_motion='reduce', service_workers='block')
            for n in ('index', 'desk-ai', 'me', 'picker', 'article', 'repos', 'topics'):
                g = c.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e)))
                g.goto(f'http://localhost:8796/{n}.html', wait_until='domcontentloaded'); g.wait_for_timeout(1300)
                x = g.evaluate(CON); o = g.evaluate('document.documentElement.scrollWidth-innerWidth')
                ck(not er and o <= 0 and not x, f'{n} {sc}: lỗi JS {er[:2]} · tràn {o}px · tương phản kém {x}')
                if n == 'index':
                    g.evaluate("document.querySelector('.srch').click()"); g.wait_for_timeout(500); g.keyboard.type('unity'); g.wait_for_timeout(1200)
                    ck(not er and g.locator('[role=option]').count() > 0, f'index {sc}: tìm "unity" ra {g.locator("[role=option]").count()} kết quả {er[:1]}'); g.keyboard.press('Escape'); g.wait_for_timeout(200)
                    r = g.evaluate("[...document.querySelectorAll('.gen-sec .card')].map(c=>c.getBoundingClientRect()).map(r=>[r.top,r.bottom])")
                    full = sum(1 for t, z in r if z <= 844); ck(r[0][0] <= 200 and full >= 2, f'index {sc}: bài đầu y={r[0][0]:.0f}, {full} bài trọn màn đầu')
                    g.set_viewport_size(dict(width=1440, height=900)); g.wait_for_timeout(500)
                    hl = g.evaluate("[...document.querySelectorAll('.gen-sec .card.hl:not(.read)')].filter(c=>c.getBoundingClientRect().bottom<=900&&getComputedStyle(c).backgroundColor!==getComputedStyle(document.body).backgroundColor).length")
                    ck(hl >= 3, f'index {sc} 1440: {hl} ô nổi bật trọn màn đầu')
                g.close()
            c.close()
        b.close()
finally: srv.terminate()
sys.exit(bool(bad))
