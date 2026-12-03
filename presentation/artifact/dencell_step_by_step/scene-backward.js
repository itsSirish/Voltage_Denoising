const { seg, eo, ei, eio, eob, lerp } = kit;
// part: [cx, cy, name, gradient size, weights, when the blame arrives]
const BK = {
  loss: [1600, 730, 'loss', '', '', 1.8], y: [1400, 730, 'ŷ', '', '', 2.3], fu: [1150, 730, 'fusion', '0.45', '4,289', 2.9], cm: [860, 730, '1×1 mix', '0.32', '14.4k', 3.5], cg: [470, 730, 'CNN filters (3 × 3, stacked 5 deep)', '0.26', '83.6k', 4.1],
  lf: [1770, 400, 'ŷ<sub>LF</sub>', '', '', 3.6], dr: [1590, 400, 'draw layer', '0.23', '99.3k', 4.2], dn: [1390, 400, 'decoder small nets', '0.062', '4.73 M', 4.8], ds: [1170, 400, 'decoder reading + 360 canvases', '0.082 / 0.004', '2.37 M + 138k', 5.4], ed: [975, 400, 'encoder → decoder', '0.071', '37.4k', 6.0], en: [800, 400, 'encoder small nets', '0.025', '149k', 6.6], es: [610, 400, 'space attention', '0.042', '74.9k', 7.2], et: [420, 400, 'time attention', '0.050', '74.9k', 7.8], pf: [210, 400, 'patch filters', '0.029', '24.7k', 8.4] };
const BK_P1 = ['loss', 'y', 'fu', 'cm', 'cg'], BK_P2 = ['fu', 'lf', 'dr', 'dn', 'ds', 'ed', 'en', 'es', 'et', 'pf'];
function bkCols(cx, cy, cols, dx, h, r) {
  const xs = cols.map((n, i) => cx + (i - (cols.length - 1) / 2) * dx), ys = (n) => Array.from({ length: n }, (_, i) => n === 1 ? cy : cy - h / 2 + i * h / (n - 1));
  let s = '';
  for (let c = 0; c + 1 < cols.length; c++) { let d = ''; ys(cols[c]).forEach(a => ys(cols[c + 1]).forEach(b => { d += 'M' + xs[c] + ' ' + a.toFixed(1) + 'L' + xs[c + 1] + ' ' + b.toFixed(1); })); s += '<path d="' + d + '" style="fill:none;stroke:currentColor;stroke-width:1.2;opacity:.6"/>'; }
  cols.forEach((n, c) => ys(n).forEach(y => { s += '<circle cx="' + xs[c] + '" cy="' + y.toFixed(1) + '" r="' + r + '" style="fill:currentColor"/>'; }));
  return s;
}
function bkPart(id) {
  const [cx, cy] = BK[id]; let s = '';
  if (id === 'et') { const ys = Array.from({ length: 8 }, (_, i) => cy - 77 + i * 22); let d = ''; ys.forEach((a, i) => ys.forEach((b, j) => { if (j > i) d += 'M' + cx + ' ' + a + 'C' + (cx + 20 + (j - i) * 9) + ' ' + a + ' ' + (cx + 20 + (j - i) * 9) + ' ' + b + ' ' + cx + ' ' + b; })); s += '<path d="' + d + '" style="fill:none;stroke:currentColor;stroke-width:1.2;opacity:.6"/>' + ys.map(y => '<circle cx="' + cx + '" cy="' + y + '" r="6" style="fill:currentColor"/>').join(''); }
  else if (id === 'es') { let d = '', c = ''; for (let r = 0; r < 4; r++) for (let q = 0; q < 3; q++) { const x = cx - 34 + q * 34, y = cy - 51 + r * 34; if (!(r === 1 && q === 1)) d += 'M' + cx + ' ' + (cy - 17) + 'L' + x + ' ' + y; c += '<circle cx="' + x + '" cy="' + y + '" r="6" style="fill:currentColor"/>'; } s += '<path d="' + d + '" style="fill:none;stroke:currentColor;stroke-width:1.5;opacity:.6"/>' + c; }
  else if (id === 'en') s += bkCols(cx, cy, [4, 8, 4], 45, 150, 5);
  else if (id === 'ed') s += bkCols(cx, cy, [4, 6], 50, 130, 5);
  else if (id === 'ds') { let d = '', c = ''; const tx = cx - 80; for (let k = 0; k < 4; k++) c += '<circle cx="' + tx + '" cy="' + (cy - 54 + k * 36) + '" r="6" style="fill:currentColor"/>'; for (let r = 0; r < 4; r++) for (let q = 0; q < 3; q++) { const x = cx - 10 + q * 34, y = cy - 66 + r * 34; for (let k = 0; k < 4; k++) d += 'M' + tx + ' ' + (cy - 54 + k * 36) + 'L' + x + ' ' + (y + 12); c += '<rect x="' + x + '" y="' + y + '" width="24" height="24" rx="3" style="fill:color-mix(in srgb, var(--slot) 30%, var(--ground));stroke:currentColor;stroke-width:2"/>'; } s += '<path d="' + d + '" style="fill:none;stroke:currentColor;stroke-width:1;opacity:.45"/>' + c; }
  else if (id === 'dn') s += bkCols(cx, cy, [5, 9, 5], 50, 160, 5);
  else if (id === 'dr') { s += bkCols(cx - 40, cy, [5], 0, 120, 5); let d = ''; for (let k = 0; k < 5; k++) d += 'M' + (cx - 40) + ' ' + (cy - 60 + k * 30) + 'L' + (cx + 10) + ' ' + cy; s += '<path d="' + d + '" style="fill:none;stroke:currentColor;stroke-width:1.2;opacity:.6"/>'; for (let r = 0; r < 4; r++) for (let q = 0; q < 4; q++) s += '<rect x="' + (cx + 12 + q * 13) + '" y="' + (cy - 26 + r * 13) + '" width="12" height="12" style="fill:currentColor;opacity:' + (0.3 + ((r * 4 + q) % 5) * 0.12).toFixed(2) + '"/>'; }
  else if (id === 'cg') { const sp = [9, 9, 9, 9, 9]; sp.forEach((g, k) => { const x0 = cx - 160 + k * 72; for (let r = 0; r < 3; r++) for (let q = 0; q < 3; q++) s += '<rect x="' + (x0 + q * g) + '" y="' + (cy - 30 + r * g) + '" width="7" height="7" style="fill:currentColor"/>'; if (k < 4) s += '<path d="M' + (x0 + 2 * g + 12) + ' ' + cy + 'H' + (x0 + 66) + '" style="stroke:currentColor;stroke-width:2;opacity:.6"/>'; }); }
  else if (id === 'cm') s += bkCols(cx, cy, [6, 4], 70, 130, 5);
  else if (id === 'fu') s += bkCols(cx, cy, [5, 6, 4, 1], 50, 130, 5);
  return '<g class="bk-' + id + '" style="color:color-mix(in srgb, var(--second) 30%, var(--ground))">' + s + '</g>';
}
kit.scene('backward', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    let s = '<svg class="art" viewBox="0 0 1920 1080">';
    this.hops = [];
    [BK_P1, BK_P2].forEach(P => { for (let i = 1; i < P.length; i++) this.hops.push([P[i - 1], P[i]]); });
    this.hops.forEach(([a, b]) => { const A = BK[a], B = BK[b]; s += '<path class="bk-hop" pathLength="1" d="M' + A[0] + ' ' + A[1] + ' L' + B[0] + ' ' + B[1] + '" style="fill:none;stroke:var(--accent);stroke-width:5;stroke-dasharray:1 1;opacity:.55"/>'; });
    Object.keys(BK).forEach(id => { if (!['loss', 'y', 'lf', 'pf'].includes(id)) s += bkPart(id); });
    s += '<circle class="bk-p" r="12" style="fill:var(--accent);stroke:var(--ground);stroke-width:3"/><circle class="bk-p" r="12" style="fill:var(--accent);stroke:var(--ground);stroke-width:3"/></svg>';
    this.svg = kit.h(s);
    L.append(this.svg);
    this.hp = [...this.svg.querySelectorAll('.bk-hop')];
    this.pp = [...this.svg.querySelectorAll('.bk-p')];
    this.grp = {};
    Object.keys(BK).forEach(id => { this.grp[id] = this.svg.querySelector('.bk-' + id); });
    // data nodes and the patch filters as real tiles
    const pill = (id) => { const [cx, cy, nm] = BK[id]; return kit.h('<div style="position:absolute;left:' + (cx - 50) + 'px;top:' + (cy - 34) + 'px;width:100px;height:68px;box-sizing:border-box;border:3px dashed var(--second);border-radius:34px;background:var(--ground);display:flex;align-items:center;justify-content:center"><p style="margin:0;font-size:30px;font-weight:700">' + nm + '</p></div>'); };
    this.pills = { loss: pill('loss'), y: pill('y'), lf: pill('lf') };
    this.pf = W.crop(kit, 'patch_filters.png', 2240, 896, 22, 14, 688, 276, 140, 372, 140, 56, 'fig');
    this.pf.style.outline = '3px solid color-mix(in srgb, var(--second) 30%, var(--ground))';
    L.append(this.pills.loss, this.pills.y, this.pills.lf, this.pf);
    // labels: name, then gradient size and weight count once the blame arrives
    this.lab = {}; this.num = {};
    Object.keys(BK).forEach(id => {
      const [cx, cy, nm, gn, wn] = BK[id];
      if (['loss', 'y', 'lf'].includes(id)) return;
      const w = id === 'cg' ? 380 : 190;
      const e = kit.h('<div class="words" style="left:' + (cx - w / 2) + 'px;top:' + (cy + 92) + 'px;width:' + w + 'px;gap:2px;align-items:center;text-align:center"><p class="lab" style="position:static;font-size:20px;white-space:normal;color:var(--second);font-weight:600">' + nm + '</p><p class="lab num" style="position:static;font-size:20px;white-space:normal;color:var(--accent);font-weight:700">grad ' + gn + '</p><p class="lab num" style="position:static;font-size:18px;white-space:normal">' + wn + ' weights</p></div>');
      L.append(e); this.lab[id] = e; this.num[id] = [e.children[1], e.children[2]];
    });
    this.grpL = [kit.h('<p class="lab tr" style="left:160px;top:262px;font-weight:700">transformer</p>'), kit.h('<p class="lab cn" style="left:160px;top:600px;font-weight:700">CNN</p>')];
    L.append(...this.grpL);
    this.caps = [kit.h('<p class="cap">Backpropagation: the blame for the error runs backwards along every connection. “grad” = how strongly it pulls on that part’s weights.</p>'), kit.h('<p class="cap">AdamW nudges every weight at once (learning rate 1e-4). In this one step each part changes by about 0.1–0.3% of its size.</p>'), kit.h('<p class="cap">The cell terms (L<sub>trace</sub>, L<sub>amp</sub>, training only) act on ROI averages of ŷ. At the start of stage B, their pull on the CNN is 50–90× that of the pixel loss.</p>')];
    g.append(...this.caps);
    this.head = W.head(kit, 'Training · backpropagation', 'Blame flows back through every part');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 20, 1, 1.008);
    const base = eo(seg(t, 0.2, 1.2));
    this.svg.style.opacity = base.toFixed(3);
    this.grpL.forEach((e, i) => W.fade(kit, e, t, 0.4 + i * 0.2, 0.8 + i * 0.2));
    const nudge = seg(t, 10.0, 13.0), sh = nudge > 0 && nudge < 1 ? Math.sin(nudge * Math.PI) : 0;
    Object.keys(BK).forEach((id, n) => {
      const a = BK[id][5], on = eo(seg(t, a, a + 0.35));
      const tw = sh * (0.5 + 0.5 * Math.sin(t * 9 + n * 1.7));
      const col = 'color-mix(in srgb, var(--accent) ' + Math.round(on * (85 - 35 * tw)) + '%, color-mix(in srgb, var(--second) 30%, var(--ground)))';
      if (this.grp[id]) { this.grp[id].style.color = col; this.grp[id].style.transform = 'translateY(' + (sh * 2 * Math.sin(t * 7 + n)).toFixed(2) + 'px)'; }
      if (this.pills[id]) { this.pills[id].style.opacity = base.toFixed(3); this.pills[id].style.borderColor = on > 0.5 ? 'var(--accent)' : ''; this.pills[id].style.boxShadow = '0 0 0 ' + (5 * on).toFixed(1) + 'px color-mix(in srgb, var(--accent) 35%, transparent)'; }
      if (this.lab[id]) { this.lab[id].style.opacity = (0.35 + 0.65 * Math.max(base * 0.5, on)).toFixed(3); this.num[id].forEach(e => { e.style.opacity = on.toFixed(3); }); }
    });
    const pfOn = eo(seg(t, BK.pf[5], BK.pf[5] + 0.35));
    this.pf.style.opacity = base.toFixed(3);
    this.pf.style.outlineColor = pfOn > 0.5 ? 'var(--accent)' : '';
    this.hp.forEach((p, i) => { const [a, b] = this.hops[i]; p.style.strokeDashoffset = (1 - seg(t, BK[a][5], BK[b][5])).toFixed(3); });
    [BK_P1, BK_P2].forEach((P, k) => {
      const c = this.pp[k]; let x = [BK[P[0]][0], BK[P[0]][1]];
      for (let i = 1; i < P.length; i++) { const A = BK[P[i - 1]], B = BK[P[i]]; if (t >= A[5]) { const f = eio(seg(t, A[5], B[5])); x = [lerp(A[0], B[0], f), lerp(A[1], B[1], f)]; } }
      c.setAttribute('cx', x[0].toFixed(1)); c.setAttribute('cy', x[1].toFixed(1));
      c.style.opacity = t >= BK[P[0]][5] && t < BK[P[P.length - 1]][5] + 0.3 ? 1 : 0;
    });
    W.fade(kit, this.caps[0], t, 1.8, 2.4, 9.6, 10.0);
    W.fade(kit, this.caps[1], t, 10.0, 10.5, 14.4, 14.8);
    W.slide(kit, this.caps[2], t, 14.8, 15.4, 0, 16);
  },
});