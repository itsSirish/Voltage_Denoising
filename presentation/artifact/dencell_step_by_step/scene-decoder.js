const { seg, eo, ei, eio, eob, lerp } = kit;
const DC_F = ['t−4', 't−3', 't−2', 't−1', 't+1', 't+2', 't+3', 't+4'];
const DC_MX = (i) => 96 + (i % 2) * 240, DC_MY = (i) => 352 + Math.floor(i / 2) * 124;
const DC_V = [700, 330, 400];
// when each canvas picture appears: start, then (after reading, after its small network) for rounds 1-4
const DC_T = [7.0, 8.6, 9.8, 10.8, 11.8, 12.8, 13.8, 14.8, 15.8];
kit.scene('decoder', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    // IN: the 2,880 descriptions, one map per neighbouring frame
    this.inLab = kit.h('<div class="words" style="left:96px;top:250px;width:520px;gap:2px"><p class="lab" style="position:static;color:var(--main);font-weight:700">IN: 2,880 descriptions</p><p class="lab" style="position:static;font-size:22px">one per patch of each neighbouring frame</p></div>');
    L.append(this.inLab);
    this.maps = []; this.mapLabs = [];
    for (let i = 0; i < 8; i++) {
      const e = W.crop(kit, 'mem_pc1_' + i + '.png', 240, 96, 0, 0, 240, 96, DC_MX(i), DC_MY(i), 220, 88, 'px');
      this.maps.push(e); L.append(e);
    }
    this.mapLabs = [kit.h('<p class="lab">t−4</p>'), kit.h('<p class="lab">t−3</p>'), kit.h('<p class="lab">t−2</p>'), kit.h('<p class="lab">t−1</p>'), kit.h('<p class="lab">t+1</p>'), kit.h('<p class="lab">t+2</p>'), kit.h('<p class="lab">t+3</p>'), kit.h('<p class="lab">t+4</p>')];
    this.mapLabs.forEach((e, i) => { e.style.left = DC_MX(i) + 'px'; e.style.top = (DC_MY(i) - 28) + 'px'; e.style.fontSize = '22px'; L.append(e); });
    this.mapNote = kit.h('<p class="lab" style="left:96px;top:846px;font-size:22px;white-space:normal;width:470px">shown: the first summary number of each description. It already shows the anatomy.</p>');
    L.append(this.mapNote);
    // IN: 360 blank canvases, one per patch of frame t
    let s = '<svg class="art" viewBox="0 0 1920 1080"><defs><pattern id="decoder-cv" width="36" height="36" patternUnits="userSpaceOnUse" x="700" y="340"><rect x="2" y="2" width="32" height="32" rx="3" style="fill:color-mix(in srgb, var(--slot) 12%, var(--ground));stroke:color-mix(in srgb, var(--slot) 45%, var(--ground));stroke-width:1.5"/></pattern></defs>';
    s += '<g class="decoder-grid"><rect x="700" y="340" width="1080" height="432" fill="url(#decoder-cv)"/><rect x="1314" y="522" width="32" height="32" rx="3" style="fill:var(--slot)"/></g>';
    for (let i = 0; i < 8; i++) s += '<path class="decoder-ln" d="M' + DC_V[0] + ' ' + (DC_V[1] + 200) + ' C640 ' + (DC_V[1] + 200) + ' ' + (DC_MX(i) + 300) + ' ' + (DC_MY(i) + 44) + ' ' + (DC_MX(i) + 222) + ' ' + (DC_MY(i) + 44) + '" style="fill:none;stroke:var(--slot);stroke-width:3"/>';
    s += W.net('decoder', [{ x: 1170, n: 6 }, { x: 1230, n: 10 }, { x: 1290, n: 6 }], 400, 660, 7, 'var(--slot)') + '</svg>';
    this.svg = kit.h(s);
    L.append(this.svg);
    this.grid = this.svg.querySelector('.decoder-grid');
    this.ln = [...this.svg.querySelectorAll('.decoder-ln')];
    this.net = [...this.svg.querySelectorAll('.decoder-l'), ...this.svg.querySelectorAll('.decoder-n')];
    this.gridLab = kit.h('<div class="words" style="left:700px;top:250px;width:1100px;gap:2px"><p class="lab" style="position:static;color:var(--slot);font-weight:700">IN: 360 blank canvases, one per patch of frame t</p><p class="lab" style="position:static;font-size:22px">each starts as a learned guess; ROI 7’s canvas is the dark one</p></div>');
    L.append(this.gridLab);
    // ROI 7's canvas, turned into pixels after every half-round
    this.cv = DC_T.map((a, i) => W.crop(kit, 'slot_step_' + i + '.png', 288, 288, 0, 0, 288, 288, DC_V[0], DC_V[1], DC_V[2], DC_V[2], 'px'));
    L.append(...this.cv);
    this.cvBox = kit.h('<div style="position:absolute;left:' + (DC_V[0] + 133) + 'px;top:' + (DC_V[1] + 133) + 'px;width:134px;height:134px;box-sizing:border-box;border:4px solid var(--slot)"></div>');
    L.append(this.cvBox);
    this.st = [kit.h('<p class="lab">start: the learned canvas</p>'), kit.h('<p class="lab">round 1 · after reading</p>'), kit.h('<p class="lab">round 1 · after its small network</p>'), kit.h('<p class="lab">round 2 · after reading</p>'), kit.h('<p class="lab">round 2 · after its small network</p>'), kit.h('<p class="lab">round 3 · after reading</p>'), kit.h('<p class="lab">round 3 · after its small network</p>'), kit.h('<p class="lab">round 4 · after reading</p>'), kit.h('<p class="lab">round 4 · after its small network</p>')];
    this.st.forEach(e => { e.style.left = DC_V[0] + 'px'; e.style.top = (DC_V[1] + DC_V[2] + 14) + 'px'; e.style.color = 'var(--second)'; e.style.fontWeight = '700'; L.append(e); });
    this.cvNote = kit.h('<p class="lab" style="left:700px;top:788px;font-size:22px">ROI 7’s canvas (green box) and its neighbours, shown as pixels</p>');
    this.netLab = kit.h('<p class="lab" style="left:1130px;top:680px;font-size:22px;width:220px;white-space:normal;text-align:center">its own small network</p>');
    this.ask = kit.h('<p class="chip sl" style="left:700px;top:262px;font-size:24px;border-color:var(--slot)">“which descriptions help me?”</p>');
    L.append(this.cvNote, this.netLab, this.ask);
    // OUT
    this.out = W.crop(kit, 'sum.png', 2773, 730, 706.2, 49.5, 665.3, 665.3, 1400, 330, 420, 420);
    this.outFrame = kit.h('<div style="position:absolute;left:1400px;top:330px;width:420px;height:420px;box-sizing:border-box;border:2px dashed var(--main)"></div>');
    this.outLab = kit.h('<div class="words" style="left:1400px;top:766px;width:440px;gap:2px"><p class="lab" style="position:static;color:var(--main);font-weight:700">OUT: frame t, ŷ<sub>LF</sub></p><p class="lab" style="position:static;font-size:22px;white-space:normal">each canvas → 16 × 16 pixels, tiled together</p></div>');
    this.arrow = kit.h('<p class="op" style="left:1320px;top:500px;font-size:60px">→</p>');
    L.append(this.outFrame, this.out, this.outLab, this.arrow);
    this.caps = [kit.h('<p class="cap">Each round, every canvas asks “which descriptions help me?”, reads a weighted mix of them (any patch of any of the 8 frames, and the other canvases), then passes its own small network. 4 rounds.</p>'), kit.h('<p class="cap">The cell appears on ROI 7’s canvas, although the decoder has never seen frame t.</p>')];
    g.append(...this.caps);
    this.head = W.head(kit, 'Step 7 · Transformer: the decoder', 'Painting frame t on blank canvases');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 22, 1, 1.01);
    // part 1: what goes in
    W.fade(kit, this.inLab, t, 0.3, 0.8);
    this.maps.forEach((e, i) => { W.slide(kit, e, t, 0.5 + i * 0.15, 1.1 + i * 0.15, -30, 0); W.fade(kit, this.mapLabs[i], t, 0.6 + i * 0.15, 1.0 + i * 0.15); });
    W.fade(kit, this.mapNote, t, 2.0, 2.5);
    const og = [6.2, 6.8];
    this.grid.style.opacity = (eo(seg(t, 2.6, 3.4)) * (1 - ei(seg(t, og[0], og[1])))).toFixed(3);
    this.grid.style.clipPath = 'inset(0 0 ' + ((1 - eio(seg(t, 2.6, 3.8))) * 100).toFixed(1) + '% 0)';
    W.fade(kit, this.gridLab, t, 2.8, 3.3, og[0], og[1]);
    // part 2: ROI 7's canvas grows out of the grid and goes round 4 times
    const gr = eio(seg(t, 6.4, 7.4));
    const sx = 1314 / 1, sc = lerp(32 / DC_V[2], 1, gr);
    this.cv.forEach((e, i) => {
      const a = DC_T[i], vis = i === 0 ? eo(seg(t, 6.6, 7.0)) : eo(seg(t, a - 0.2, a + 0.2));
      e.style.opacity = (i === 0 ? vis : vis).toFixed(3);
      e.style.transformOrigin = '0 0';
      e.style.transform = 'translate(' + lerp(1314 + 0 - DC_V[0] - 16 * sc * 0, 0, gr).toFixed(1) + 'px,' + lerp(522 - DC_V[1], 0, gr).toFixed(1) + 'px) scale(' + sc.toFixed(4) + ')';
      W.fade(kit, this.st[i], t, a - 0.1, a + 0.2, i < 8 ? DC_T[i + 1] - 0.2 : 99, i < 8 ? DC_T[i + 1] : 99);
    });
    this.cvBox.style.opacity = eo(seg(t, 7.2, 7.6));
    W.fade(kit, this.cvNote, t, 7.4, 7.9);
    W.fade(kit, this.ask, t, 7.6, 8.0, 16.2, 16.6);
    // reading: lines to the descriptions light up; small network: its nodes light up
    let rd = 0, nt = 0;
    for (let r = 0; r < 4; r++) {
      const a = 8.0 + r * 2.0;
      rd = Math.max(rd, Math.sin(Math.PI * seg(t, a - 0.1, a + 0.8)));
      nt = Math.max(nt, Math.sin(Math.PI * seg(t, a + 1.0, a + 1.9)));
    }
    this.ln.forEach((l, i) => { l.style.opacity = (0.15 * eo(seg(t, 7.6, 8.0)) * (1 - ei(seg(t, 16.2, 16.6))) + 0.75 * rd).toFixed(3); l.style.strokeWidth = (2 + 3 * rd).toFixed(2); });
    this.net.forEach((n, i) => { n.style.opacity = ((0.3 + 0.7 * nt) * eo(seg(t, 7.6, 8.0))).toFixed(3); });
    W.fade(kit, this.netLab, t, 7.8, 8.2);
    W.fade(kit, this.caps[0], t, 8.0, 8.6, 16.0, 16.4);
    // part 3: what comes out
    this.arrow.style.opacity = eo(seg(t, 16.6, 17.0));
    W.fade(kit, this.outFrame, t, 16.8, 17.2);
    this.out.style.opacity = t > 17.0 ? 1 : 0;
    this.out.style.clipPath = W.raster(seg(t, 17.0, 19.0), 5);
    W.fade(kit, this.outLab, t, 17.2, 17.7);
    W.slide(kit, this.caps[1], t, 17.6, 18.2, 0, 16);
  },
});