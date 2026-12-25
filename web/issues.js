/* Bộ chọn số báo ở trang chủ: ◀ ngày ▶ + danh sách 14 ngày; đổi ngày KHÔNG tải lại trang.
   Nguồn: issues.json (bản cron, công khai) + localStorage 'press.issues' (bản bạn tự chạy, chỉ ở máy này). Mọi chữ hiển thị bằng textContent. */
(() => {
  const D = document, bar = D.querySelector('[data-issues]'), grid = D.querySelector('main .grid[data-gen]') || D.querySelector('main .grid'); if (!bar || !grid) return;
  const ctl = bar.querySelector('.isu-c'), sel = bar.querySelector('[data-isu-sel]'), line = bar.querySelector('[data-isu-line]');
  const pad = n => String(n).padStart(2, '0'), dm = d => pad(d.getDate()) + '.' + pad(d.getMonth() + 1), hm = d => pad(d.getHours()) + ':' + pad(d.getMinutes());
  const no = date => { const n = Math.round((Date.parse(date) - Date.parse('2026-11-20')) / 864e5) + 1; return 'Số ' + String(Math.max(n, 1)).padStart(4, '0'); };
  const el = (t, cls, txt) => { const x = D.createElement(t); if (cls) x.className = cls; if (txt != null) x.textContent = txt; return x; };
  let origNodes = null; const TODAY = bar.dataset.today, origLine = line.textContent, cache = {};

  const localList = () => { try { const l = JSON.parse(localStorage.getItem('press.issues')); return Array.isArray(l) ? l : []; } catch (e) { return []; } };
  let list = [], cur = 0;
  const label = (e, i) => e.src === 'local' ? dm(new Date(e.ts)) + ' ' + hm(new Date(e.ts)) + ' · ' + e.by + ' (máy này)' : (e.date === TODAY ? 'Hôm nay' : dm(new Date(e.date + 'T00:00')) + ' · ' + e.by) + (e.date === TODAY ? ' · ' + e.by : '');
  const info = e => { const t = new Date(e.ts); return (e.no || no(e.date)) + ' · ' + dm(t) + ' ' + hm(t) + ' · chạy bởi ' + e.by + (e.src === 'local' ? ' (máy này)' : '') + ' · ' + e.new + ' mới, ' + (e.up || 0) + ' cập nhật' + (e.srcs ? ' · ' + e.srcs + ' nguồn' : ''); };
  const say = old => D.dispatchEvent(new CustomEvent('press:cards', { detail: { old } })), more = () => D.querySelector('[data-more-box]');
  // đang xem số cũ: thay dòng trạng thái bằng 'Đang xem số …' + đường về
  const stl = D.querySelector('.readall'), gn = D.getElementById('gn'), hide = on => { [stl, more(), D.querySelector('[data-rest]'), D.querySelector('[data-stale]')].forEach(x => { if (x) x.style.display = on ? 'none' : ''; }); };
  let old = null, gt = '';
  async function show(i) {
    const e = list[i]; if (!e) return; cur = i; sel.value = String(i);
    const isToday = e.src !== 'local' && e.date === TODAY;
    if (isToday) { if (origNodes) grid.replaceChildren(...origNodes); origNodes = null; line.textContent = origLine; if (old) { old.remove(); old = null; gn.textContent = gt; } hide(0); say(false); return; }
    let arts = e.articles;
    if (!arts) { grid.classList.add('sk-load'); line.textContent = 'Đang tải số báo…'; try { arts = cache[e.file] = cache[e.file] || (await (await fetch(e.file)).json()).articles; } catch (x) { grid.classList.remove('sk-load'); line.textContent = 'Không tải được số báo này. Kiểm tra mạng rồi chọn lại ngày.'; return; } }
    grid.classList.remove('sk-load');
    if (cur !== i) return;   // người dùng đã chuyển tiếp
    if (!origNodes) origNodes = [...grid.childNodes];
    grid.replaceChildren(...arts.slice(0, 24).map(window.PressRow)); line.textContent = info(e); hide(1);
    if (!old) { gt = gn.textContent; old = el('p', 'oldl'); gn.after(old); }
    const d = new Date(e.ts), b = el('button', 'btn', 'Về số mới nhất'); b.type = 'button'; b.addEventListener('click', () => show(list.findIndex(x => x.src !== 'local' && x.date === TODAY)));
    gn.textContent = 'Số ngày ' + d.getDate() + '/' + (d.getMonth() + 1) + (e.src === 'local' ? ' (bạn tự chạy)' : ''); old.replaceChildren(b); say(true);
  }
  const idle = f => ('requestIdleCallback' in window ? requestIdleCallback(f, { timeout: 2000 }) : setTimeout(f, 300));
  addEventListener('load', () => idle(async () => {
    const one = !!D.querySelector('[data-oneday]'); let pub = [];   // trang một ngày: đổi ngày bằng liên kết; bộ chọn này chỉ còn để mở bản bạn tự chạy
    try { pub = (await (await fetch('issues.json')).json()).issues || []; } catch (e) {} if (one) pub = pub.filter(e => e.date === TODAY);
    const loc = localList().map(x => Object.assign({}, x, { src: 'local', articles: (x.articles || []).map(a => ({ id: a.id, t: a.title, u: a.url, s: a.source, p: a.published, x: a.summary, sid: a.sid, st: a.isNew === false ? 'repeat' : 'new' })) }));
    list = pub.concat(loc).filter(e => e.ts).sort((a, b) => Date.parse(b.ts) - Date.parse(a.ts)).slice(0, 14 + loc.length);
    if (list.length < 2) return;
    list.forEach((e, i) => { const o = el('option', '', label(e, i)); o.value = i; sel.append(o); }); sel.querySelector('option:not([value])') && sel.querySelector('option:not([value])').remove();
    const ci = list.findIndex(e => e.src !== 'local' && e.date === TODAY), li = list.findIndex(e => e.src === 'local' && e.date === TODAY && (ci < 0 || Date.parse(e.ts) > Date.parse(list[ci].ts)));
    cur = li >= 0 && !one ? li : Math.max(0, ci); sel.value = String(cur); ctl.hidden = false; if (li >= 0 && !one) show(li);   // bản tự chạy hôm nay mới hơn bản cron → hiện ngay, không bắt chọn tay
    sel.addEventListener('change', () => show(+sel.value));
    bar.querySelector('[data-isu-prev]').addEventListener('click', () => show(Math.min(cur + 1, list.length - 1)));
    bar.querySelector('[data-isu-next]').addEventListener('click', () => show(Math.max(cur - 1, 0)));
  }));
})();
