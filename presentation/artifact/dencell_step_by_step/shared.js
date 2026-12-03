// DenCell film: shared helpers. Every scene builds from these; none keeps state between frames.
window.W = {
  fmt(v, d) {
    const s = Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
    return (v < 0 ? '−' : '') + s;
  },
  sgn(v, d) { return (v < 0 ? '−' : '+') + W.fmt(Math.abs(v), d); },
  // opacity in over a..b, out over c..d
  fade(kit, el, t, a, b, c, d) {
    let o = kit.eo(kit.seg(t, a, b));
    if (c !== undefined) o *= 1 - kit.ei(kit.seg(t, c, d));
    el.style.opacity = o.toFixed(3);
    return o;
  },
  // eased slide-in from an offset (dx, dy), with fade
  slide(kit, el, t, a, b, dx, dy, ease, extra) {
    const p = (ease || kit.eo)(kit.seg(t, a, b));
    el.style.opacity = kit.clamp01(kit.seg(t, a, a + (b - a) * 0.5)).toFixed(3);
    el.style.transform = 'translate(' + ((1 - p) * dx).toFixed(1) + 'px,' + ((1 - p) * dy).toFixed(1) + 'px)' + (extra || '');
    return p;
  },
  // a rectangle (sx, sy, sw, sh) of an uploaded figure, shown at (x, y, w, h)
  crop(kit, name, iw, ih, sx, sy, sw, sh, x, y, w, h, cls) {
    const el = kit.h('<div class="tile ' + (cls || '') + '"></div>');
    el.style.backgroundImage = 'url(' + kit.assets.url(name) + ')';
    el.style.left = x + 'px'; el.style.top = y + 'px'; el.style.width = w + 'px'; el.style.height = h + 'px';
    el.style.backgroundSize = (iw * w / sw).toFixed(2) + 'px ' + (ih * h / sh).toFixed(2) + 'px';
    el.style.backgroundPosition = (-sx * w / sw).toFixed(2) + 'px ' + (-sy * h / sh).toFixed(2) + 'px';
    return el;
  },
  // the scene heading, top left: a step tag, one line, an optional sentence
  head(kit, tag, title, sub, w) {
    return kit.h('<div class="words" style="left:96px;top:52px;width:' + (w || 1720) + 'px"><p class="tag">' + tag + '</p><h2 class="line">' + title + '</h2>' + (sub ? '<p class="sub">' + sub + '</p>' : '') + '</div>');
  },
  headIn(kit, el, t, t0) {
    const k = el.children;
    k[0].style.opacity = kit.eo(kit.seg(t, t0, t0 + 0.5)).toFixed(3);
    kit.TextFx.fadeFromRight(k[1], t, t0 + 0.1);
    if (k[2]) { const p = kit.eo(kit.seg(t, t0 + 0.8, t0 + 1.4)); k[2].style.opacity = p.toFixed(3); k[2].style.transform = 'translateX(' + ((1 - p) * 26).toFixed(1) + 'px)'; }
  },
  // a number counting from v0 to v1 over a..b
  count(kit, el, t, a, b, v0, v1, d, signed, post) {
    const v = v0 + (v1 - v0) * kit.eo(kit.seg(t, a, b));
    el.textContent = (signed ? W.sgn(v, d) : W.fmt(v, d)) + (post || '');
    return v;
  },
  // clip that fills a picture row by row, left to right, like a scan: p in 0..1
  raster(p, rows) {
    if (p >= 1) return 'none';
    if (p <= 0) return 'inset(0 0 100% 0)';
    const q = p * rows, r = Math.floor(q), f = ((q - r) * 100).toFixed(2), yA = (r / rows * 100).toFixed(2), yB = ((r + 1) / rows * 100).toFixed(2);
    return 'polygon(0% 0%, 100% 0%, 100% ' + yA + '%, ' + f + '% ' + yA + '%, ' + f + '% ' + yB + '%, 0% ' + yB + '%)';
  },
  // a small network: columns [{x, n}] spread over y0..y1; one path of lines per layer, one group of dots per column
  net(cls, cols, y0, y1, r, color) {
    const ys = (n) => Array.from({ length: n }, (_, i) => n === 1 ? (y0 + y1) / 2 : y0 + i * (y1 - y0) / (n - 1));
    let s = '';
    for (let c = 0; c + 1 < cols.length; c++) {
      const A = ys(cols[c].n), B = ys(cols[c + 1].n); let d = '';
      A.forEach(a => B.forEach(b => { d += 'M' + cols[c].x + ' ' + a.toFixed(1) + 'L' + cols[c + 1].x + ' ' + b.toFixed(1); }));
      s += '<path class="' + cls + '-l" d="' + d + '" style="fill:none;stroke:color-mix(in srgb, var(--second) 22%, var(--ground));stroke-width:1.2"/>';
    }
    cols.forEach(col => { s += '<g class="' + cls + '-n">' + ys(col.n).map(y => '<circle cx="' + col.x + '" cy="' + y.toFixed(1) + '" r="' + r + '" style="fill:' + color + '"/>').join('') + '</g>'; });
    return s;
  },
  // slow camera push on a layer: never still, never reversing
  push(kit, el, t, dur, a, b) { el.style.transform = 'scale(' + kit.lerp(a || 1, b || 1.025, kit.eio(kit.seg(t, 0, dur))).toFixed(4) + ')'; },
};