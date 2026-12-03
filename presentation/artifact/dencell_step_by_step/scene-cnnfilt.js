const { seg, eo, ei, eio, eob, lerp } = kit;
const CF_ID = [26, 4, 19, 0, 2, 29];
const CF_W = { 26: [0.145, -0.052, 0.148, 0.175, 0.253, -0.076, 0.117, 0.262, -0.325], 4: [0.103, 0.154, -0.125, 0.268, -0.09, -0.125, 0.269, 0.102, 0.175], 19: [0.266, 0.096, -0.014, 0.166, 0.064, -0.061, -0.01, 0.279, -0.035], 0: [0.163, -0.198, 0.252, 0.133, 0.256, 0.046, -0.288, 0.254, 0.081], 2: [-0.024, -0.088, 0.078, -0.065, 0.237, 0.141, 0.227, 0.052, 0.076], 29: [0.183, -0.3, 0.188, 0.232, -0.062, 0.162, -0.117, -0.097, 0.303] };
const CF_X = (i) => 96 + i * 284, CF_MY = 470, CF_S = 260, CF_ROWS = 16;
kit.scene('cnnfilt', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.f = []; this.fl = []; this.q = []; this.s = []; this.cur = [];
    CF_ID.forEach((id, i) => {
      const x = CF_X(i);
      const tile = W.crop(kit, 'l1_filter_' + id + '.png', 120, 120, 0, 0, 120, 120, x + 55, 270, 150, 150, 'px fig');
      tile.style.outline = '2px solid var(--rule)';
      CF_W[id].forEach((w, k) => tile.append(kit.h('<p class="num" style="position:absolute;margin:0;left:' + ((k % 3) * 50) + 'px;top:' + (Math.floor(k / 3) * 50 + 15) + 'px;width:50px;text-align:center;font-size:16px;font-weight:700;color:var(--second);text-shadow:0 0 3px var(--ground), 0 0 3px var(--ground)">' + W.fmt(w, 2) + '</p>')));
      this.f.push(tile);
      this.fl.push(kit.h('<p class="lab" style="left:' + (x + 55) + 'px;top:232px;font-size:24px;color:var(--cnn);font-weight:700">filter ' + id + '</p>'));
      this.q.push(W.crop(kit, 'l1_map_' + id + '_quiet.png', 320, 320, 0, 0, 320, 320, x, CF_MY, CF_S, CF_S, 'px'));
      this.s.push(W.crop(kit, 'l1_map_' + id + '_spike.png', 320, 320, 0, 0, 320, 320, x, CF_MY, CF_S, CF_S, 'px'));
      this.cur.push(kit.h('<div style="position:absolute;left:0;top:0;width:22px;height:22px;box-sizing:border-box;border:4px solid var(--amber)"></div>'));
    });
    L.append(...this.f, ...this.fl, ...this.q, ...this.s, ...this.cur);
    this.frames = CF_ID.map((id, i) => kit.h('<div style="position:absolute;left:' + CF_X(i) + 'px;top:' + CF_MY + 'px;width:' + CF_S + 'px;height:' + CF_S + 'px;box-sizing:border-box;border:2px dashed var(--rule)"></div>'));
    L.prepend(...this.frames);
    this.state = [kit.h('<p class="lab" style="left:96px;top:748px;font-size:30px;color:var(--second)"><b>Quiet frame:</b> each stamp slides over frame t and leaves one map</p>'), kit.h('<p class="lab sp" style="left:96px;top:748px;font-size:30px"><b>Spike frame:</b> the same 9 numbers, slid over the spike frame</p>')];
    L.append(...this.state);
    this.cap = kit.h('<p class="cap">Each first-layer filter is one 3 × 3 stamp: 9 learned numbers, the same at every pixel (ROI 7 crop). At the spike, the cell shows up in the maps.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Step 8b · CNN: the filters', 'Small stamps slide over the frame', 'Like the transformer’s patch filters, but 3 × 3 and moved one pixel at a time.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 14, 1, 1.01);
    this.f.forEach((e, i) => { const a = 0.4 + i * 0.18, p = eob(seg(t, a, a + 0.6), 1.6); e.style.opacity = Math.min(1, seg(t, a, a + 0.2)).toFixed(3); e.style.transform = 'scale(' + lerp(0.5, 1, p).toFixed(3) + ')'; W.fade(kit, this.fl[i], t, a + 0.1, a + 0.5); });
    this.frames.forEach((e, i) => W.fade(kit, e, t, 1.4 + i * 0.05, 1.8 + i * 0.05));
    W.fade(kit, this.state[0], t, 1.8, 2.3, 6.6, 6.9);
    W.fade(kit, this.state[1], t, 7.0, 7.4);
    for (let i = 0; i < 6; i++) {
      const a = 2.0 + i * 0.25, b = a + 3.0, a2 = 7.2 + i * 0.2, b2 = a2 + 2.2;
      const p1 = seg(t, a, b), p2 = seg(t, a2, b2);
      this.q[i].style.opacity = t > a ? 1 : 0;
      this.q[i].style.clipPath = W.raster(p1, CF_ROWS);
      this.s[i].style.opacity = t > a2 ? 1 : 0;
      this.s[i].style.clipPath = W.raster(p2, CF_ROWS);
      const p = p2 > 0 ? p2 : p1, on = (p1 > 0 && p1 < 1) || (p2 > 0 && p2 < 1);
      const qq = p * CF_ROWS, r = Math.min(CF_ROWS - 1, Math.floor(qq)), u = qq - Math.floor(qq);
      this.cur[i].style.opacity = on ? 1 : 0;
      this.cur[i].style.transform = 'translate(' + (CF_X(i) + u * CF_S - 11).toFixed(1) + 'px,' + (CF_MY + (r + 0.5) * CF_S / CF_ROWS - 11).toFixed(1) + 'px)';
    }
    W.slide(kit, this.cap, t, 10.0, 10.6, 0, 16);
  },
});