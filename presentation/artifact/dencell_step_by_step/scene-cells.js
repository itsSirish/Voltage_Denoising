const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('cells', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.tile = W.crop(kit, 'pred_B_ep2.png', 320, 320, 0, 0, 320, 320, 96, 290, 360, 360, 'px');
    this.ring = kit.h('<svg class="art" viewBox="0 0 1920 1080"><ellipse class="cells-roi" cx="276" cy="470" rx="64" ry="66" style="fill:none;stroke:var(--amber);stroke-width:5;stroke-dasharray:10 7"/></svg>');
    this.roi = this.ring.querySelector('.cells-roi');
    this.lt = kit.h('<p class="lab" style="left:96px;top:660px;color:var(--second)">the model’s picture, with one <b class="am">cell outline</b></p>');
    this.c0 = kit.h('<p class="chip" style="left:96px;top:716px;font-size:26px">drawn by hand</p>');
    this.c1 = kit.h('<p class="chip" style="left:96px;top:776px;font-size:26px">or found automatically (NMF)</p>');
    // two traces of one cell: measured (noisy) and the model's, with a spike
    const X0 = 600, W0 = 560, Y0 = 300, H0 = 240, n = 90;
    const spike = (i) => Math.exp(-Math.pow((i - 58) / 3.2, 2)) * 1;
    const pts = (f) => Array.from({ length: n }, (_, i) => (i ? 'L' : 'M') + (X0 + i * W0 / (n - 1)).toFixed(1) + ' ' + (Y0 + H0 - 40 - f(i) * 150).toFixed(1)).join('');
    const noise = (i) => 0.16 * Math.sin(i * 12.9898) + 0.1 * Math.sin(i * 78.233 + 1.3) + 0.06 * Math.sin(i * 3.1);
    const base = (i) => 0.28 + 0.06 * Math.sin(i / 9);
    const svg = '<svg class="art" viewBox="0 0 1920 1080"><path d="M' + X0 + ' ' + (Y0 + H0 - 40) + 'H' + (X0 + W0) + 'M' + X0 + ' ' + Y0 + 'V' + (Y0 + H0 - 40) + '" style="fill:none;stroke:var(--rule);stroke-width:3"/>' +
      '<path class="cells-m" d="' + pts((i) => base(i) + noise(i) + spike(i) * 0.7) + '" pathLength="1" style="fill:none;stroke:var(--muted);stroke-width:2.5"/>' +
      '<path class="cells-s" d="' + pts((i) => base(i) + spike(i) * 0.63) + '" pathLength="1" style="fill:none;stroke:var(--accent);stroke-width:5;stroke-linecap:round"/></svg>';
    this.chart = kit.h(svg);
    this.m = this.chart.querySelector('.cells-m'); this.s = this.chart.querySelector('.cells-s');
    this.ml = kit.h('<p class="lab" style="left:600px;top:252px"><b style="color:var(--muted)">— measured</b> &nbsp; <b class="sp">— the model</b></p>');
    this.ml2 = kit.h('<p class="lab" style="left:600px;top:548px">average of all pixels in the outline, over time</p>');
    // spike heights
    this.bars = kit.h('<svg class="art" viewBox="0 0 1920 1080"><rect x="1330" y="400" width="80" height="140" style="fill:var(--muted)"/><rect class="cells-b" x="1450" y="415" width="80" height="125" style="fill:var(--accent)"/></svg>');
    this.bl = kit.h('<p class="lab" style="left:1300px;top:552px;width:260px;white-space:normal;text-align:center">spike heights: measured and model</p>');
    this.w1 = kit.h('<p class="chip c1" style="left:600px;top:640px;border-color:var(--main);background:var(--trl)"><b>1</b> &nbsp;the average trace must match</p>');
    this.w2 = kit.h('<p class="chip c2" style="left:600px;top:716px;border-color:var(--accent)"><b>2</b> &nbsp;the spike heights must match</p>');
    L.append(this.tile, this.ring, this.lt, this.c0, this.c1, this.chart, this.ml, this.ml2, this.bars, this.bl, this.w1, this.w2);
    this.cap = kit.h('<p class="cap">The outlines are used <b>only here, in training</b>: never inside the model, and never when you use it.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Training · cell checks', 'Do the cells come out right?');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.4);
    W.push(kit, this.layer, t, 12, 1, 1.015);
    W.slide(kit, this.tile, t, 0.4, 1.0, 0, 22);
    this.roi.style.opacity = eo(seg(t, 1.2, 1.6)).toFixed(3);
    this.roi.setAttribute('transform', 'translate(276 470) scale(' + lerp(1.4, 1, eob(seg(t, 1.2, 1.9), 1.6)).toFixed(3) + ') translate(-276 -470)');
    W.fade(kit, this.lt, t, 1.6, 2.1);
    W.slide(kit, this.c0, t, 2.0, 2.5, -20, 0); W.slide(kit, this.c1, t, 2.4, 2.9, -20, 0);
    W.fade(kit, this.ml, t, 3.0, 3.5); W.fade(kit, this.ml2, t, 3.2, 3.7);
    this.m.style.strokeDasharray = '1'; this.m.style.strokeDashoffset = (1 - eio(seg(t, 3.2, 4.8))).toFixed(4);
    this.s.style.strokeDasharray = '1'; this.s.style.strokeDashoffset = (1 - eio(seg(t, 4.4, 6.0))).toFixed(4);
    W.slide(kit, this.w1, t, 4.4, 5.0, 26, 0);
    W.fade(kit, this.bars, t, 6.8, 7.4); W.fade(kit, this.bl, t, 7.0, 7.6);
    W.slide(kit, this.w2, t, 6.8, 7.4, 26, 0);
    W.slide(kit, this.cap, t, 8.8, 9.5, 0, 16);
  },
});
