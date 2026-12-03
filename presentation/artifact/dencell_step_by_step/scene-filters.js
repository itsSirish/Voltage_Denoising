const { seg, eo, ei, eio, eob, lerp } = kit;
const FI_Y0 = [42, 361, 680], FI_ID = [61, 38, 42], FI_V = [5.94, 5.6, 5.43];
const FI_A = [0.9, 4.4, 6.5], FI_FILL = [[1.7, 3.2], [4.9, 5.6], [7.0, 7.6]], FI_COL = [[3.3, 3.9], [5.6, 6.1], [7.6, 8.1]], FI_CHIP = [3.7, 6.0, 8.0];
const FI_PX = 110, FI_FX = 520, FI_QX = 930, FI_Y = 300, FI_S = 300, FI_CX = 1440;
kit.scene('filters', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.P = W.crop(kit, 'filter_math.png', 1530, 977, 32, 42, 285, 285, FI_PX, FI_Y, FI_S, FI_S, 'px');
    this.P.style.transformOrigin = '0 0';
    this.F = FI_Y0.map(y => W.crop(kit, 'filter_math.png', 1530, 977, 555, y, 286, 285, FI_FX, FI_Y, FI_S, FI_S, 'px fig'));
    this.Q = FI_Y0.map(y => W.crop(kit, 'filter_math.png', 1530, 977, 1080, y, 286, 285, FI_QX, FI_Y, FI_S, FI_S, 'px fig'));
    this.F.forEach(e => { e.style.outline = '2px solid var(--rule)'; });
    this.Q.forEach(e => { e.style.outline = '2px solid var(--rule)'; });
    L.append(this.P, ...this.F, ...this.Q);
    this.cur = [0, 1].map(() => kit.h('<div style="position:absolute;left:0;top:0;width:19px;height:19px;box-sizing:border-box;border:3px solid var(--amber)"></div>'));
    L.append(...this.cur);
    this.times = kit.h('<p class="op" style="left:438px;top:404px">×</p>');
    this.eq = kit.h('<p class="op" style="left:850px;top:404px">=</p>');
    this.add = kit.h('<p class="lab" style="left:1258px;top:428px;font-size:30px;color:var(--second)">add up →</p>');
    L.append(this.times, this.eq, this.add);
    this.pl = kit.h('<p class="lab" style="left:110px;top:256px">ROI 7’s patch</p>');
    this.fl = [kit.h('<p class="lab" style="left:520px;top:256px">learned filter 61</p>'), kit.h('<p class="lab" style="left:520px;top:256px">learned filter 38</p>'), kit.h('<p class="lab" style="left:520px;top:256px">learned filter 42</p>')];
    this.ql = kit.h('<p class="lab" style="left:930px;top:256px">pixel by pixel product</p>');
    L.append(this.pl, ...this.fl, this.ql);
    this.chips = FI_ID.map((id, i) => kit.h('<p class="chip" style="left:' + FI_CX + 'px;top:' + (316 + i * 84) + 'px"><span style="color:var(--muted);font-weight:400">filter ' + id + '  </span><span class="num">+5.9</span></p>'));
    L.append(...this.chips);
    this.cn = this.chips.map(c => c.children[1]);
    this.more = kit.h('<p class="lab" style="left:1446px;top:570px">… and 93 more filters</p>');
    L.append(this.more);
    // ROI 7's token: 96 numbers
    this.strip = W.crop(kit, 'token_strip.png', 1764, 146, 14, 14, 1736, 118, 110, 720, 1700, 104, 'fig');
    this.stripLab = kit.h('<p class="lab" style="left:110px;top:672px;color:var(--second)"><b>ROI 7’s token:</b> 96 numbers, one per filter (red +, blue −)</p>');
    L.append(this.strip, this.stripLab);
    // the same filters on every patch
    this.grid = W.crop(kit, 'patch_filters.png', 2240, 896, 0, 0, 2240, 896, 110, 300, 860, 344, 'fig');
    this.gridLab = kit.h('<p class="lab" style="left:110px;top:256px">the 96 learned 16 × 16 filters (25k weights)</p>');
    L.append(this.grid, this.gridLab);
    const MX = [111, 567, 1023, 1479];
    this.maps = MX.map((x, i) => W.crop(kit, 'patch_slide.png', 1955, 1003, x, 649, 423, 169, 1060 + (i % 2) * 385, 300 + Math.floor(i / 2) * 200, 355, 142, 'px fig'));
    this.mapLabs = [kit.h('<p class="lab">filter 61 → 12 × 30 scores</p>'), kit.h('<p class="lab">filter 38</p>'), kit.h('<p class="lab">filter 42</p>'), kit.h('<p class="lab">filter 43</p>')];
    this.mapLabs.forEach((e, i) => { e.style.left = (1060 + (i % 2) * 385) + 'px'; e.style.top = (262 + Math.floor(i / 2) * 200) + 'px'; e.style.fontSize = '26px'; });
    L.append(...this.maps, ...this.mapLabs);
    // 8 frames of tokens
    let d = '<svg class="art" viewBox="0 0 1920 1080"><defs><pattern id="filters-cells" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" style="fill:var(--trl);stroke:color-mix(in srgb, var(--main) 45%, var(--trl));stroke-width:1"/></pattern></defs>';
    for (let i = 0; i < 8; i++) d += '<g class="filters-sheet"><rect x="0" y="0" width="480" height="192" fill="url(#filters-cells)" style="stroke:var(--main);stroke-width:3"/></g>';
    this.deck = kit.h(d + '</svg>');
    L.append(this.deck);
    this.sheets = [...this.deck.querySelectorAll('.filters-sheet')];
    this.tot = kit.h('<div class="words" style="left:960px;top:330px;width:860px;gap:12px"><p class="big num filters-n" style="position:static">2,880 tokens</p><p class="sub" style="font-size:32px">8 frames × 360 patches, each token 96 numbers</p></div>');
    L.append(this.tot);
    this.n = this.tot.querySelector('.filters-n');
    this.deckLab = kit.h('<p class="lab" style="left:150px;top:652px">frames t−4 … t+4 (never t)</p>');
    L.append(this.deckLab);
    this.cap = kit.h('<p class="cap">The <b>same</b> filters slide over all 360 patches: each gives a 12 × 30 map of scores (shown on the average image).</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Step 3 · Transformer: tokens', 'Patch × filter, add up: one number');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.2);
    W.push(kit, this.layer, t, 17, 1, 1.015);
    const out1 = [10.2, 10.7];
    // the patch arrives from the last scene's zoom, then waits
    const pm = eio(seg(t, 0, 0.9));
    this.P.style.transform = 'translate(' + lerp(781 - FI_PX, 0, pm).toFixed(1) + 'px,' + lerp(399 - FI_Y, 0, pm).toFixed(1) + 'px) scale(' + lerp(358 / FI_S, 1, pm).toFixed(4) + ')';
    this.P.style.opacity = 1 - ei(seg(t, out1[0], out1[1]));
    W.fade(kit, this.pl, t, 0.7, 1.1, out1[0], out1[1]);
    W.fade(kit, this.times, t, 0.9, 1.3, out1[0], out1[1]);
    W.fade(kit, this.eq, t, 1.5, 1.9, out1[0], out1[1]);
    W.fade(kit, this.ql, t, 1.6, 2.0, out1[0], out1[1]);
    W.fade(kit, this.add, t, 3.0, 3.4, out1[0], out1[1]);
    let cr = -1, cc = 0;
    for (let i = 0; i < 3; i++) {
      const a = FI_A[i], b = i < 2 ? FI_A[i + 1] : out1[0];
      const pin = eob(seg(t, a, a + 0.6), 1.5), pout = ei(seg(t, b, b + 0.5));
      this.F[i].style.opacity = (Math.min(1, seg(t, a, a + 0.3)) * (1 - pout)).toFixed(3);
      this.F[i].style.transform = 'translateY(' + ((1 - pin) * -60 + pout * -40).toFixed(1) + 'px)';
      W.fade(kit, this.fl[i], t, a + 0.1, a + 0.5, b, b + 0.4);
      const f = seg(t, FI_FILL[i][0], FI_FILL[i][1]);
      const col = eio(seg(t, FI_COL[i][0], FI_COL[i][1]));
      this.Q[i].style.clipPath = W.raster(f, 16);
      this.Q[i].style.opacity = (f > 0 ? 1 : 0) * (1 - seg(t, FI_COL[i][0] + 0.25, FI_COL[i][1]));
      this.Q[i].style.transform = 'translate(' + (col * (FI_CX + 60 - FI_QX - 150)).toFixed(1) + 'px,' + (col * (330 + i * 84 - FI_Y - 150)).toFixed(1) + 'px) scale(' + lerp(1, 0.12, col).toFixed(3) + ')';
      if (f > 0 && f < 1) { const q = f * 16; cr = Math.floor(q); cc = Math.floor((q - cr) * 16); }
      // chip: appears, counts, then flies into the token strip
      const ci = eob(seg(t, FI_CHIP[i], FI_CHIP[i] + 0.5), 1.6);
      const fly = eio(seg(t, 9.0 + i * 0.12, 9.8 + i * 0.12));
      const tx = 110 + (FI_ID[i] + 0.5) * 1700 / 96 - FI_CX - 90, ty = 772 - (316 + i * 84) - 26;
      this.chips[i].style.opacity = (Math.min(1, seg(t, FI_CHIP[i], FI_CHIP[i] + 0.3)) * (1 - seg(t, 9.6 + i * 0.12, 9.9 + i * 0.12))).toFixed(3);
      this.chips[i].style.transform = 'translate(' + (fly * tx + (1 - ci) * 30).toFixed(1) + 'px,' + (fly * ty).toFixed(1) + 'px) scale(' + lerp(1, 0.45, fly).toFixed(3) + ')';
      this.cn[i].textContent = W.sgn(lerp(FI_V[i] / 2, FI_V[i], eo(seg(t, FI_CHIP[i], FI_CHIP[i] + 0.7))), 1);
    }
    this.cur.forEach((c, k) => {
      c.style.opacity = cr >= 0 ? 1 : 0;
      c.style.transform = 'translate(' + ((k ? FI_FX : FI_PX) + Math.max(0, cc) * 18.75 - 0.2).toFixed(1) + 'px,' + (FI_Y + Math.max(0, cr) * 18.75 - 0.2).toFixed(1) + 'px)';
    });
    W.fade(kit, this.more, t, 8.5, 8.9, out1[0], out1[1]);
    // the token fills in
    this.strip.style.clipPath = 'inset(0 ' + ((1 - eio(seg(t, 9.3, 10.4))) * 100).toFixed(2) + '% 0 0)';
    const o2 = [13.6, 14.1];
    this.strip.style.opacity = (t > 9.3 ? 1 : 0) * (1 - ei(seg(t, o2[0], o2[1])));
    W.fade(kit, this.stripLab, t, 9.6, 10.1, o2[0], o2[1]);
    // same filters everywhere
    W.fade(kit, this.grid, t, 10.6, 11.2, o2[0], o2[1]);
    this.grid.style.transform = 'translateY(' + ((1 - eo(seg(t, 10.6, 11.4))) * 24).toFixed(1) + 'px)';
    W.fade(kit, this.gridLab, t, 10.8, 11.3, o2[0], o2[1]);
    this.maps.forEach((m, i) => {
      const a = 11.4 + i * 0.35;
      m.style.opacity = (t > a ? 1 : 0) * (1 - ei(seg(t, o2[0], o2[1])));
      m.style.clipPath = W.raster(seg(t, a, a + 0.9), 12);
      W.fade(kit, this.mapLabs[i], t, a, a + 0.4, o2[0], o2[1]);
    });
    W.fade(kit, this.cap, t, 11.0, 11.6, o2[0], o2[1]);
    // eight frames of tokens
    this.sheets.forEach((s, i) => {
      const p = eob(seg(t, 13.9 + i * 0.13, 14.6 + i * 0.13), 1.4);
      s.style.opacity = Math.min(1, seg(t, 13.9 + i * 0.13, 14.2 + i * 0.13));
      s.setAttribute('transform', 'translate(' + (150 + i * 30) + ' ' + (lerp(160, 0, p) + 290 + (7 - i) * 22) + ')');
    });
    W.fade(kit, this.deckLab, t, 15.0, 15.5);
    W.slide(kit, this.tot, t, 14.4, 15.0, 0, 20);
    W.count(kit, this.n, t, 14.4, 15.8, 1440, 2880, 0, false, ' tokens');
  },
});