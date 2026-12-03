const { seg, eo, ei, eio, eob, lerp } = kit;
const TM_SRC = [14, 264, 515, 765, 1016, 1266, 1516, 1767], TM_SLOT = [0, 1, 2, 3, 5, 6, 7, 8];
const TM_A = [0.111, 0.110, 0.179, 0.136, 0.119, 0.101, 0.121, 0.124], TM_AL = ['0.11', '0.11', '0.18', '0.14', '0.12', '0.10', '0.12', '0.12'];
const TM_SC = [-0.41, -1.46, 0.95, -0.42, 0.11, -0.23, -0.48, -0.05], TM_W = [0.087, 0.030, 0.338, 0.086, 0.146, 0.105, 0.081, 0.126];
const TM_X = (s) => 75 + s * 200 + 85, TM_TY = 300, TM_CX = TM_X(3), TM_CY = 752;
const TM_SB = 680, TM_SK = 100, TM_WB = 900, TM_WK = 800;
kit.scene('time', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.tiles = TM_SRC.map((x, i) => W.crop(kit, 'attn_time.png', 1981, 1114, x, 46, 201, 200, 75 + TM_SLOT[i] * 200, TM_TY, 170, 170));
    L.append(...this.tiles);
    this.slot = kit.h('<div style="position:absolute;left:875px;top:300px;width:170px;height:170px;box-sizing:border-box;border:3px dashed var(--rule);display:flex;align-items:center;justify-content:center"><p class="lab" style="position:static">t: not seen</p></div>');
    L.append(this.slot);
    this.labs = [kit.h('<p class="lab">t−4</p>'), kit.h('<p class="lab">t−3</p>'), kit.h('<p class="lab">t−2</p>'), kit.h('<p class="lab" style="color:var(--main);font-weight:700">t−1 asks</p>'), kit.h('<p class="lab">t+1</p>'), kit.h('<p class="lab">t+2</p>'), kit.h('<p class="lab">t+3</p>'), kit.h('<p class="lab">t+4</p>')];
    this.labs.forEach((e, i) => { e.style.left = (75 + TM_SLOT[i] * 200 - 15) + 'px'; e.style.top = '482px'; e.style.width = '200px'; e.style.textAlign = 'center'; });
    L.append(...this.labs);
    this.ring = kit.h('<div style="position:absolute;left:675px;top:300px;width:170px;height:170px;box-sizing:border-box;border:5px solid var(--main)"></div>');
    this.win = kit.h('<div style="position:absolute;left:475px;top:300px;width:170px;height:170px;box-sizing:border-box;border:6px solid var(--amber)"></div>');
    L.append(this.ring, this.win);
    // reading lines, thickness = real weight
    let s = '<svg class="art" viewBox="0 0 1920 1080">';
    TM_SLOT.forEach((sl, i) => {
      const x = TM_X(sl), d = 'M' + x + ' 572 C' + x + ' 680 ' + TM_CX + ' 650 ' + TM_CX + ' ' + (TM_CY - 6);
      s += '<path class="time-ln" pathLength="1" d="' + d + '" style="fill:none;stroke:var(--main);stroke-linecap:round;stroke-width:' + (TM_A[i] * 75).toFixed(1) + ';stroke-dasharray:1 1"/>';
      s += '<path class="time-fl" pathLength="1" d="' + d + '" style="fill:none;stroke:var(--ground);stroke-linecap:round;stroke-width:' + (TM_A[i] * 22).toFixed(1) + ';stroke-dasharray:0.015 0.07"/>';
    });
    s += '<rect class="time-chip" x="' + (TM_CX - 30) + '" y="' + TM_CY + '" width="60" height="60" rx="6" style="fill:var(--main)"/>';
    s += '<path class="time-zero" d="M60 ' + TM_SB + 'H1860" style="stroke:var(--rule);stroke-width:2"/><path class="time-base" d="M60 ' + TM_WB + 'H1860" style="stroke:var(--muted);stroke-width:2"/><path class="time-eq" d="M60 ' + (TM_WB - 0.125 * TM_WK) + 'H1860" style="stroke:var(--muted);stroke-width:2;stroke-dasharray:3 9"/></svg>';
    this.svg = kit.h(s);
    L.append(this.svg);
    this.ln = [...this.svg.querySelectorAll('.time-ln')];
    this.fl = [...this.svg.querySelectorAll('.time-fl')];
    this.chip = this.svg.querySelector('.time-chip');
    this.zero = this.svg.querySelector('.time-zero');
    this.base = this.svg.querySelector('.time-base');
    this.eqln = this.svg.querySelector('.time-eq');
    this.wl = TM_AL.map((v, i) => { const e = kit.h('<p class="lab num" style="color:var(--main);font-weight:700">' + v + '</p>'); e.style.left = (TM_X(TM_SLOT[i]) - 40) + 'px'; e.style.top = '526px'; e.style.width = '80px'; e.style.textAlign = 'center'; return e; });
    L.append(...this.wl);
    this.chipLab = kit.h('<p class="lab" style="left:810px;top:762px;color:var(--second)">a weighted mix: t−1’s updated token</p>');
    L.append(this.chipLab);
    // one head: scores, then softmax weights
    this.bars = TM_SC.map((v, i) => { const e = kit.h('<div style="position:absolute;width:104px;border-radius:3px;background:var(--main)"></div>'); e.style.left = (TM_X(TM_SLOT[i]) - 52) + 'px'; return e; });
    L.append(...this.bars);
    this.sl = TM_SC.map((v, i) => { const e = kit.h('<p class="lab num" style="color:var(--second);width:120px;text-align:center">' + W.sgn(v, 2) + '</p>'); e.style.left = (TM_X(TM_SLOT[i]) - 60) + 'px'; e.style.top = (v >= 0 ? TM_SB - v * TM_SK - 40 : TM_SB - v * TM_SK + 6) + 'px'; return e; });
    this.wv = TM_W.map((v, i) => { const e = kit.h('<p class="lab num" style="color:var(--second);font-weight:700;width:120px;text-align:center">' + W.fmt(v, 2) + '</p>'); e.style.left = (TM_X(TM_SLOT[i]) - 60) + 'px'; e.style.top = (TM_WB - v * TM_WK - 40) + 'px'; return e; });
    L.append(...this.sl, ...this.wv);
    this.t1 = kit.h('<p class="lab" style="left:96px;top:538px;font-size:30px;color:var(--second)"><b>One head</b> (block 1, head 3): how well t−1’s question matches each frame’s key</p>');
    this.t2 = kit.h('<p class="lab" style="left:96px;top:538px;font-size:30px;color:var(--second)"><b>Softmax</b> turns the scores into weights that add up to 1. t−2 wins.</p>');
    this.eqLab = kit.h('<p class="lab" style="left:1560px;top:' + (TM_WB - 0.125 * TM_WK - 38) + 'px;font-size:24px">equal share, 1/8</p>');
    L.append(this.t1, this.t2, this.eqLab);
    this.cap = kit.h('<p class="cap">A head is one independent way of choosing. Each of the 4 heads has its own small question, key and value weights (96 → 24 numbers).</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Step 4 · Transformer: attention in time', 'Each patch looks at itself in the other frames', 'ROI 7’s patch in frame t−1 asks. Line thickness = its real weight (block 1, 4 heads averaged).');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 16, 1, 1.012);
    this.tiles.forEach((e, i) => {
      const p = eob(seg(t, 0.2 + i * 0.08, 0.9 + i * 0.08), 1.5);
      e.style.opacity = Math.min(1, seg(t, 0.2 + i * 0.08, 0.5 + i * 0.08)).toFixed(3);
      e.style.transform = 'translateY(' + ((1 - p) * 40).toFixed(1) + 'px)';
    });
    W.fade(kit, this.slot, t, 0.9, 1.3);
    this.labs.forEach((e, i) => W.fade(kit, e, t, 0.6 + i * 0.08, 1.0 + i * 0.08));
    W.fade(kit, this.ring, t, 1.2, 1.6);
    // part A: the lines draw in, values flow down to the asking token
    const outA = [6.0, 6.5];
    this.ln.forEach((l, i) => {
      const p = eio(seg(t, 1.6 + i * 0.12, 2.6 + i * 0.12));
      l.style.strokeDashoffset = (1 - p).toFixed(3);
      l.style.opacity = (1 - ei(seg(t, outA[0], outA[1]))).toFixed(3);
    });
    this.fl.forEach((l) => { l.style.strokeDashoffset = (-t * 0.35).toFixed(3); l.style.opacity = (eo(seg(t, 3.2, 3.6)) * (1 - ei(seg(t, outA[0], outA[1])))).toFixed(3); });
    this.wl.forEach((e, i) => W.fade(kit, e, t, 2.0 + i * 0.12, 2.4 + i * 0.12, outA[0], outA[1]));
    const cp = eob(seg(t, 3.0, 3.6), 1.8);
    this.chip.style.opacity = (Math.min(1, seg(t, 3.0, 3.2)) * (1 - ei(seg(t, outA[0], outA[1])))).toFixed(3);
    this.chip.setAttribute('transform', 'translate(' + TM_CX + ' ' + (TM_CY + 30) + ') scale(' + lerp(0.3, 1, cp).toFixed(3) + ') translate(' + -TM_CX + ' ' + -(TM_CY + 30) + ')');
    W.fade(kit, this.chipLab, t, 3.4, 3.9, outA[0], outA[1]);
    // part B: one head's scores morph into softmax weights
    W.fade(kit, this.t1, t, 6.4, 6.9, 9.4, 9.7);
    W.fade(kit, this.t2, t, 9.8, 10.3);
    this.zero.style.opacity = eo(seg(t, 6.5, 7.0)) * (1 - ei(seg(t, 9.6, 10.6)));
    this.base.style.opacity = eo(seg(t, 9.8, 10.4));
    this.eqln.style.opacity = eo(seg(t, 10.8, 11.3));
    W.fade(kit, this.eqLab, t, 10.9, 11.4);
    const m = eio(seg(t, 9.6, 11.0));
    this.bars.forEach((b, i) => {
      const g0 = eob(seg(t, 6.8 + i * 0.1, 7.5 + i * 0.1), 1.3);
      const v = TM_SC[i] * g0;
      const sTop = Math.min(TM_SB, TM_SB - v * TM_SK), sBot = Math.max(TM_SB, TM_SB - v * TM_SK);
      const wTop = TM_WB - TM_W[i] * TM_WK;
      const top = lerp(sTop, wTop, m), bot = lerp(sBot, TM_WB, m);
      b.style.top = top.toFixed(1) + 'px';
      b.style.height = Math.max(0, bot - top).toFixed(1) + 'px';
      b.style.opacity = t > 6.8 + i * 0.1 ? 1 : 0;
      const hi = i === 2 ? 0 : eo(seg(t, 11.2, 11.8));
      b.style.background = 'color-mix(in srgb, var(--main) ' + Math.round(100 - 55 * hi) + '%, var(--ground))';
      W.fade(kit, this.sl[i], t, 7.4 + i * 0.1, 7.8 + i * 0.1, 9.5, 9.8);
      W.fade(kit, this.wv[i], t, 10.7 + i * 0.06, 11.1 + i * 0.06);
    });
    const wp = eob(seg(t, 11.2, 11.8), 1.6);
    this.win.style.opacity = eo(seg(t, 11.2, 11.5)).toFixed(3);
    this.win.style.transform = 'scale(' + lerp(1.25, 1, wp).toFixed(3) + ')';
    W.slide(kit, this.cap, t, 12.4, 13.0, 0, 16);
  },
});