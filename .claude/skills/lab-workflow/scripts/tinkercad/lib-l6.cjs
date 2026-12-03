// Lab 6（全尺寸「電路試驗板」）用的對位工具：一律用具名孔位（A1..J63、Y／Z 為下方軌）
// 全尺寸板的列序和小板相反：上半 A–E（A 在最上）、下半 F–J（J 在最下）。
// 上方兩條軌的孔名都叫 X，用 y 區分：上面那條是 −、下面那條是 +（xTop(col, '-'|'+')）。
module.exports = (p) => {
  const wait = (ms) => p.waitForTimeout(ms);
  const read = (cls) => p.evaluate((cls) => {
    const top = Array.from(document.querySelectorAll('#breadboardTab svg [class*="cgfx__"]'))
      .filter(e => !e.parentElement.closest('[class*="cgfx__"]'));
    const pt = (gg) => {
      const m = gg.getScreenCTM(); const ln = gg.querySelector('line');
      const lx = ln ? parseFloat(ln.getAttribute('x1')) : 0, ly = ln ? parseFloat(ln.getAttribute('y1')) : 0;
      return { x: Math.round(m.a*lx+m.c*ly+m.e), y: Math.round(m.b*lx+m.d*ly+m.f) };
    };
    const bb = top.find(e => (e.getAttribute('class')||'').includes('breadboard'));
    const holes = {};
    for (const gg of bb.querySelectorAll('g.cgfx__terminal')) {
      const d = gg.querySelector('desc.cgfx__terminalname'); if (!d) continue;
      const k = d.textContent.trim(); const q = pt(gg);
      if (!holes[k]) holes[k] = [];
      holes[k].push(q);
    }
    const items = cls ? top.filter(e => (e.getAttribute('class')||'').includes(cls)).map(e => {
      const r = e.getBoundingClientRect();
      return { box: { x: r.x, y: r.y, w: r.width, h: r.height },
        terms: Array.from(e.querySelectorAll('g.cgfx__terminal')).map(gg => {
          const d = gg.querySelector('desc.cgfx__terminalname');
          return Object.assign({ name: d ? d.textContent.trim() : '?' }, pt(gg)); }) };
    }) : [];
    return { holes, items };
  }, cls);
  const hole = async (name) => {
    const s = await read(null);
    // 電源軌每 5 孔一組、組間有缺號：要求的欄沒有孔就取最近的一個
    const near = (L, c) => { let best = null; for (const k of Object.keys(s.holes)) { const mm = new RegExp('^' + L + '(\\d+)$').exec(k); if (!mm) continue; const d = Math.abs(+mm[1] - c); if (!best || d < best.d) best = { d, k }; } return s.holes[best.k]; };
    const m = /^X(\d+)([+-])$/.exec(name);
    if (m) { const a = near('X', +m[1]).slice().sort((u, v) => u.y - v.y); return m[2] === '-' ? a[0] : a[a.length - 1]; }
    const r = /^([YZ])(\d+)$/.exec(name);
    if (r) return near(r[1], +r[2])[0];
    const h = s.holes[name]; if (!h) throw new Error('no hole ' + name); return h[0];
  };
  const drag = async (x1,y1,x2,y2) => { await p.mouse.move(x1,y1); await p.mouse.down(); await wait(100);
    for (let i=1;i<=20;i++){ await p.mouse.move(x1+(x2-x1)*i/20, y1+(y2-y1)*i/20); await wait(25);} await wait(250); await p.mouse.up(); await wait(1100); };
  const deselect = async () => { await p.keyboard.press('Escape'); await p.mouse.click(60, 870); await wait(300); };
  // 把第 idx 個 cls 元件的端子 ti 對齊到孔 h
  const align = async (cls, hname, idx = -1, ti = 0) => {
    const log = [];
    for (let k = 0; k < 6; k++) {
      const s = await read(cls);
      const it = idx < 0 ? s.items[s.items.length + idx] : s.items[idx];
      const t0 = it.terms[ti];
      const h = await hole(hname);
      const dx = h.x - t0.x, dy = h.y - t0.y;
      log.push({ k, dx, dy });
      if (Math.abs(dx) <= 2 && Math.abs(dy) <= 2) break;
      // 點兩腳中點（電阻 bbox 很扁，點中心常選到別的）
      const mx = it.terms.reduce((a, t) => a + t.x, 0) / it.terms.length, my = it.terms.reduce((a, t) => a + t.y, 0) / it.terms.length;
      const cx = (mx + it.box.x + it.box.w / 2) / 2, cy = (my + it.box.y + it.box.h / 2) / 2;
      await drag(cx, cy, cx + dx, cy + dy); await deselect();
    }
    return log;
  };
  const termsOf = async (cls, idx = -1) => { const s = await read(cls); const it = idx < 0 ? s.items[s.items.length + idx] : s.items[idx]; return it ? it.terms : null; };
  // 每條線前都當場重讀孔位；vias 以函式給出（拿到 a、b 座標後才算）
  const wire = async (H, name, from, to, vias) => {
    await deselect();
    const a = typeof from === 'string' ? await hole(from) : from;
    const b = typeof to === 'string' ? await hole(to) : to;
    const v = typeof vias === 'function' ? vias(a, b) : (vias || []);
    const r = await H.wire(name, [a.x, a.y], [b.x, b.y], v);
    await deselect();
    return r;
  };
  return { wait, read, hole, drag, deselect, align, termsOf, wire };
};
// 找出「端子 0 落在 oldHole」的那顆 cls 元件，整顆搬到端子 0 落在 newHole
module.exports.move = async (L, cls, oldHole, newHole) => {
  const s = await L.read(cls); const h = await L.hole(oldHole);
  const idx = s.items.findIndex(it => Math.abs(it.terms[0].x - h.x) <= 3 && Math.abs(it.terms[0].y - h.y) <= 3);
  if (idx < 0) return { oldHole, found: false };
  return { oldHole, newHole, log: await L.align(cls, newHole, idx, 0) };
};
