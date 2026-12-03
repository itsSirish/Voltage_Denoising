const { seg, eo, ei, eio, eob, lerp } = kit;
const FU_CHX = [139.4, 471.2, 804.1, 1135.8, 1467.6, 1800.4, 2132.2, 2464.0];
const FU_X = 100, FU_Y = 560, FU_S = 280, FU_D = 18, FU_N = 9;
const FU_COLS = [{ x: 700, n: 11 }, { x: 860, n: 16 }, { x: 1020, n: 11 }, { x: 1160, n: 1 }];
const FU_HF = [1460, 360, 400], FU_ROWS = 20;
const FU_BARS = [[-31, 'ŷLF'], [288, 'channel 19'], [264, 'channel 25'], [208, 'channel 5'], [190, 'channel 16'], [155, 'channel 27'], [132, 'channel 14']];
kit.scene('fusion', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    // the stack: 8 CNN channel maps behind, y-hat LF in front
    this.maps = [];
    for (let i = FU_N - 1; i >= 0; i--) {
      const x = FU_X + i * FU_D, y = FU_Y - i * FU_D;
      const e = i === 0 ? W.crop(kit, 'fusion_diagram.png', 2356, 808, 66, 427, 315, 315, x, y, FU_S, FU_S) : W.crop(kit, 'cnn_channels.png', 2784, 715, FU_CHX[i - 1], 396.6, 304.8, 304.8, x, y, FU_S, FU_S);
      e.style.outline = '2px solid ' + (i === 0 ? 'var(--main)' : 'var(--cnn)');
      this.maps[i] = e;
      L.append(e);
    }
    this.stackLab = kit.h('<p class="lab" style="left:100px;top:856px;color:var(--second)"><span class="tr" style="font-weight:700">ŷ<sub style="font-size:.6em">LF</sub></span> + <span class="cn" style="font-weight:700">32 CNN channels</span> (9 of 33 shown)</p>');
    L.append(this.stackLab);
    let s = '<svg class="art" viewBox="0 0 1920 1080"><path class="fusion-pierce" pathLength="1" style="fill:none;stroke:var(--amber);stroke-width:3;stroke-dasharray:1 1"/>';
    for (let i = 0; i < FU_N; i++) s += '<circle class="fusion-dot" r="5" style="fill:var(--amber);stroke:var(--second);stroke-width:1.5"/>';
    s += '<rect class="fusion-cur" width="18" height="18" style="fill:none;stroke:var(--amber);stroke-width:4"/>';
    s += W.net('fusion', FU_COLS, 340, 860, 7, 'var(--cnn)');
    s += '<circle class="fusion-pulse" r="16" style="fill:color-mix(in srgb, var(--amber) 55%, transparent)"/>';
    s += '<rect class="fusion-hfcur" width="14" height="14" style="fill:none;stroke:var(--accent);stroke-width:3"/></svg>';
    this.svg = kit.h(s);
    L.append(this.svg);
    const q = (c) => this.svg.querySelector(c);
    this.pierce = q('.fusion-pierce'); this.cur = q('.fusion-cur'); this.pulse = q('.fusion-pulse'); this.hfcur = q('.fusion-hfcur');
    this.dots = [...this.svg.querySelectorAll('.fusion-dot')];
    this.nl = [...this.svg.querySelectorAll('.fusion-l')];
    this.nn = [...this.svg.querySelectorAll('.fusion-n')];
    this.vals = W.crop(kit, 'fusion_diagram.png', 2356, 808, 884, 95, 46, 608, 560, 340, 40, 520, 'fig');
    this.valLab = kit.h('<p class="lab" style="left:500px;top:296px;color:var(--second)">its 33 values</p>');
    L.append(this.vals, this.valLab);
    this.nlab = [kit.h('<p class="lab num">33</p>'), kit.h('<p class="lab num">64</p>'), kit.h('<p class="lab num">32</p>'), kit.h('<p class="lab num">1</p>')];
    this.nlab.forEach((e, i) => { e.style.left = (FU_COLS[i].x - 40) + 'px'; e.style.top = '880px'; e.style.width = '80px'; e.style.textAlign = 'center'; L.append(e); });
    this.out = kit.h('<div class="words" style="left:1110px;top:640px;width:300px;gap:4px"><p class="big num fusion-o" style="position:static;font-size:56px;color:var(--cnn)">+2,079</p><p class="lab" style="position:static">ADU to add here</p></div>');
    L.append(this.out);
    this.on = this.out.querySelector('.fusion-o');
    this.hfFrame = kit.h('<div style="position:absolute;left:' + FU_HF[0] + 'px;top:' + FU_HF[1] + 'px;width:' + FU_HF[2] + 'px;height:' + FU_HF[2] + 'px;box-sizing:border-box;border:2px dashed var(--cnn)"></div>');
    this.hf = W.crop(kit, 'fusion_diagram.png', 2356, 808, 1779, 121, 566, 566, FU_HF[0], FU_HF[1], FU_HF[2], FU_HF[2], 'fig');
    this.hfLab = kit.h('<p class="lab" style="left:1460px;top:316px;color:var(--cnn);font-weight:700">ŷ<sub style="font-size:.6em">HF</sub> at the spike (pink = adds)</p>');
    L.append(this.hfFrame, this.hf, this.hfLab);
    // what adds the spike
    this.bars = FU_BARS.map(([v], i) => kit.h('<div style="position:absolute;top:' + (330 + i * 70) + 'px;height:46px;border-radius:3px;background:' + (i ? 'var(--cnn)' : 'var(--main)') + ';left:' + (v < 0 ? 440 + v * 2.2 : 440) + 'px;width:' + Math.abs(v) * 2.2 + 'px;transform-origin:' + (v < 0 ? '100%' : '0') + ' 50%"></div>'));
    this.bl = [kit.h('<p class="lab tr" style="font-weight:700">ŷ<sub style="font-size:.6em">LF</sub> input</p>'), kit.h('<p class="lab">channel 19</p>'), kit.h('<p class="lab">channel 25</p>'), kit.h('<p class="lab">channel 5</p>'), kit.h('<p class="lab">channel 16</p>'), kit.h('<p class="lab">channel 27</p>'), kit.h('<p class="lab">channel 14</p>')];
    this.bl.forEach((e, i) => { e.style.left = '96px'; e.style.width = '250px'; e.style.textAlign = 'right'; e.style.top = (336 + i * 70) + 'px'; e.style.color = i ? 'var(--second)' : ''; });
    this.bv = FU_BARS.map(([v], i) => kit.h('<p class="lab num" style="color:var(--second);font-weight:700;top:' + (336 + i * 70) + 'px;left:' + (v < 0 ? 440 + 10 : 440 + v * 2.2 + 14) + 'px">' + W.sgn(v) + '</p>'));
    this.zero = kit.h('<div style="position:absolute;left:439px;top:316px;width:2px;height:500px;background:var(--second)"></div>');
    this.barT = kit.h('<p class="lab" style="left:96px;top:270px;color:var(--second)"><b>ADU added to ROI 7 at the spike</b> (vs a quiet frame)</p>');
    L.append(...this.bars, ...this.bl, ...this.bv, this.zero, this.barT);
    this.hq = W.crop(kit, 'fusion.png', 2312, 776, 1415, 138, 432, 432, 1200, 360, 300, 300, 'fig');
    this.hs = W.crop(kit, 'fusion.png', 2312, 776, 1868, 138, 432, 432, 1530, 360, 300, 300, 'fig');
    this.hql = kit.h('<div class="words" style="left:1200px;top:300px;width:300px;gap:330px"><p class="lab" style="position:static">ŷ<sub style="font-size:.6em">HF</sub>, quiet frame</p><p class="big num fusion-q" style="position:static;font-size:48px">−44 ADU</p></div>');
    this.hsl = kit.h('<div class="words" style="left:1530px;top:300px;width:330px;gap:330px"><p class="lab sp" style="position:static;font-weight:700">ŷ<sub style="font-size:.6em">HF</sub>, spike frame</p><p class="big num fusion-s" style="position:static;font-size:48px;color:var(--accent)">+1,820 ADU</p></div>');
    this.hfMean = kit.h('<p class="lab" style="left:1200px;top:772px">ROI 7 mean</p>');
    L.append(this.hq, this.hs, this.hql, this.hsl, this.hfMean);
    this.sn = this.hsl.querySelector('.fusion-s');
    this.caps = [kit.h('<p class="cap">The same tiny network (4k weights) runs at every pixel. It starts at zero, so at first the CNN adds nothing.</p>'), kit.h('<p class="cap">The channels that light up at the spike add most of it.</p>')];
    g.append(...this.caps);
    this.head = W.head(kit, 'Step 9 · Fusion', 'Pixel by pixel: how much to add?', 'At each pixel, 33 values (ŷ<sub style="font-size:.6em">LF</sub> + 32 CNN channels) go through one tiny network: 33 → 64 → 32 → 1.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 19, 1, 1.01);
    const oA = [12.4, 12.9], fadeA = 1 - ei(seg(t, oA[0], oA[1]));
    for (let i = 0; i < FU_N; i++) {
      const a = 0.1 + (FU_N - 1 - i) * 0.13, p = eob(seg(t, a, a + 0.7), 1.3);
      this.maps[i].style.opacity = (Math.min(1, seg(t, a, a + 0.25)) * fadeA).toFixed(3);
      this.maps[i].style.transform = 'translateX(' + ((1 - p) * 220).toFixed(1) + 'px)';
    }
    this.stackLab.style.opacity = (eo(seg(t, 1.5, 1.9)) * fadeA).toFixed(3);
    // which pixel: the ROI 7 pixel, then a raster scan over the map
    const sc = seg(t, 7.6, 12.2);
    let u = 0.5, v = 0.5;
    if (sc > 0 && sc < 1) { const qq = sc * FU_ROWS, r = Math.floor(qq); v = (r + 0.5) / FU_ROWS; u = qq - r; }
    const px = FU_X + u * FU_S, py = FU_Y + v * FU_S;
    this.cur.setAttribute('x', (px - 9).toFixed(1)); this.cur.setAttribute('y', (py - 9).toFixed(1));
    this.cur.style.opacity = (eo(seg(t, 1.8, 2.2)) * fadeA).toFixed(3);
    const pl = eio(seg(t, 2.3, 3.0));
    this.pierce.setAttribute('d', 'M' + px.toFixed(1) + ' ' + py.toFixed(1) + 'L' + (px + (FU_N - 1) * FU_D).toFixed(1) + ' ' + (py - (FU_N - 1) * FU_D).toFixed(1));
    this.pierce.style.strokeDashoffset = (1 - pl).toFixed(3);
    this.pierce.style.opacity = fadeA.toFixed(3);
    this.dots.forEach((d, i) => { d.setAttribute('cx', (px + i * FU_D).toFixed(1)); d.setAttribute('cy', (py - i * FU_D).toFixed(1)); d.style.opacity = (eo(seg(t, 2.4 + i * 0.06, 2.6 + i * 0.06)) * fadeA).toFixed(3); });
    // its 33 values, then the network
    const dim = 1 - 0.65 * eo(seg(t, 7.4, 7.9));
    this.vals.style.clipPath = 'inset(0 0 ' + ((1 - eio(seg(t, 3.0, 4.1))) * 100).toFixed(2) + '% 0)';
    this.vals.style.opacity = ((t > 3.0 ? 1 : 0) * dim * fadeA).toFixed(3);
    W.fade(kit, this.valLab, t, 3.0, 3.4); this.valLab.style.opacity *= dim * fadeA;
    this.nn.forEach((n, i) => { n.style.opacity = (eo(seg(t, 4.0 + i * 0.4, 4.4 + i * 0.4)) * fadeA).toFixed(3); });
    this.nl.forEach((l, i) => { l.style.opacity = (eo(seg(t, 4.2 + i * 0.4, 4.7 + i * 0.4)) * fadeA).toFixed(3); });
    this.nlab.forEach((e, i) => { W.fade(kit, e, t, 4.0 + i * 0.4, 4.4 + i * 0.4); e.style.opacity *= fadeA; });
    const pp = seg(t, 4.3, 6.0), seg3 = Math.min(2.999, pp * 3), k = Math.floor(seg3), f = eio(seg3 - k);
    this.pulse.setAttribute('cx', lerp(FU_COLS[k].x, FU_COLS[k + 1].x, f).toFixed(1));
    this.pulse.setAttribute('cy', '600');
    this.pulse.style.opacity = (pp > 0 && pp < 1 ? 1 : 0);
    const op = eob(seg(t, 6.0, 6.6), 1.6);
    this.out.style.opacity = (Math.min(1, seg(t, 6.0, 6.3)) * dim * fadeA).toFixed(3);
    this.out.style.transform = 'translateY(' + ((1 - op) * 20).toFixed(1) + 'px)';
    W.count(kit, this.on, t, 6.0, 7.0, 1040, 2079, 0, true);
    // y-hat HF fills in, pixel by pixel, in step with the scan
    W.fade(kit, this.hfFrame, t, 6.6, 7.0, oA[0], oA[1]);
    W.fade(kit, this.hfLab, t, 6.8, 7.2, oA[0], oA[1]);
    this.hf.style.opacity = ((t > 6.9 ? 1 : 0) * fadeA).toFixed(3);
    this.hf.style.clipPath = t < 7.6 ? 'inset(' + ((0.5 - 0.5 / FU_ROWS) * 100).toFixed(2) + '% 49% ' + ((0.5 - 0.5 / FU_ROWS) * 100).toFixed(2) + '% 49%)' : W.raster(sc, FU_ROWS);
    this.hfcur.setAttribute('x', (FU_HF[0] + u * FU_HF[2] - 7).toFixed(1)); this.hfcur.setAttribute('y', (FU_HF[1] + v * FU_HF[2] - 7).toFixed(1));
    this.hfcur.style.opacity = (eo(seg(t, 6.9, 7.2)) * fadeA).toFixed(3);
    W.fade(kit, this.caps[0], t, 7.8, 8.4, oA[0], oA[1]);
    // part B: which inputs add the spike
    W.fade(kit, this.barT, t, 13.0, 13.5);
    W.fade(kit, this.zero, t, 13.0, 13.4);
    this.bars.forEach((b, i) => {
      const a = 13.3 + i * 0.25;
      b.style.opacity = t > a ? 1 : 0;
      b.style.transform = 'scaleX(' + eio(seg(t, a, a + 0.7)).toFixed(3) + ')';
      W.fade(kit, this.bl[i], t, a - 0.1, a + 0.3);
      W.fade(kit, this.bv[i], t, a + 0.5, a + 0.9);
    });
    W.slide(kit, this.hq, t, 13.6, 14.3, 30, 0);
    W.slide(kit, this.hql, t, 13.8, 14.4, 30, 0);
    W.slide(kit, this.hs, t, 14.6, 15.3, 30, 0);
    W.slide(kit, this.hsl, t, 14.8, 15.4, 30, 0);
    W.fade(kit, this.hfMean, t, 15.0, 15.4);
    W.count(kit, this.sn, t, 14.8, 16.0, 910, 1820, 0, true, ' ADU');
    W.slide(kit, this.caps[1], t, 15.6, 16.2, 0, 16);
  },
});