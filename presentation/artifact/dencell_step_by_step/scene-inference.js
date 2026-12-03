const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('inference', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.in = W.crop(kit, 'raw_t.png', 320, 320, 0, 0, 320, 320, 96, 290, 260, 260, 'px');
    this.box = kit.h('<div class="box c" style="left:470px;top:290px;width:300px;height:260px"><div class="words" style="left:24px;top:84px;width:252px;gap:6px;text-align:center"><p style="font-size:40px;font-weight:700;color:var(--cnn)">DenCell</p><p style="font-size:24px;color:var(--muted)">already trained</p></div></div>');
    this.out = W.crop(kit, 'pred_B_ep2.png', 320, 320, 0, 0, 320, 320, 890, 290, 260, 260, 'px');
    this.ar = [kit.h('<p class="op" style="left:380px;top:390px;font-size:56px">→</p>'), kit.h('<p class="op" style="left:800px;top:390px;font-size:56px">→</p>')];
    this.lab = [kit.h('<p class="lab" style="left:96px;top:566px;color:var(--second)"><b>a recording</b></p>'), kit.h('<p class="lab" style="left:890px;top:566px;color:var(--second)"><b>denoised</b></p>')];
    this.no = [kit.h('<p class="chip" style="left:1260px;top:290px;font-size:28px;border-color:var(--cnn)">the same steps as before</p>'), kit.h('<p class="chip" style="left:1260px;top:370px;font-size:28px;color:var(--muted);text-decoration:line-through">no grading</p>'), kit.h('<p class="chip" style="left:1260px;top:450px;font-size:28px;color:var(--muted);text-decoration:line-through">no cell outlines</p>')];
    this.test = kit.h('<div class="words" style="left:96px;top:660px;width:1728px;gap:8px"><p class="lab" style="position:static;color:var(--second);font-size:30px">A test: change <b>one pixel</b> of the input by</p></div>');
    this.n = kit.h('<p class="big sp num" style="left:96px;top:730px;font-size:84px">+8,593</p>');
    this.u = kit.h('<p class="lab" style="left:96px;top:826px">brightness units</p>');
    this.mid = kit.h('<p class="op" style="left:520px;top:744px;font-size:56px">→</p>');
    this.z = kit.h('<p class="big sl" style="left:640px;top:730px;font-size:84px">0</p>');
    this.zl = kit.h('<p class="lab" style="left:640px;top:826px;width:700px;white-space:normal;color:var(--second)">change in <b>that same pixel’s</b> own result: exactly zero</p>');
    L.append(this.in, this.box, this.out, ...this.ar, ...this.lab, ...this.no, this.test, this.n, this.u, this.mid, this.z, this.zl);
    this.cap = kit.h('<p class="cap">A pixel <b>never influences its own output</b>, so the noise in it cannot leak through.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Using it · inference', 'Using the trained model');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.4);
    W.push(kit, this.layer, t, 10, 1, 1.015);
    W.slide(kit, this.in, t, 0.4, 1.0, -20, 0); W.fade(kit, this.lab[0], t, 0.7, 1.2);
    W.fade(kit, this.ar[0], t, 1.0, 1.4); W.slide(kit, this.box, t, 1.2, 1.8, 0, 20); W.fade(kit, this.ar[1], t, 1.8, 2.2);
    W.slide(kit, this.out, t, 2.0, 2.6, 20, 0); W.fade(kit, this.lab[1], t, 2.3, 2.8);
    this.no.forEach((c, i) => W.slide(kit, c, t, 3.0 + i * 0.7, 3.6 + i * 0.7, 26, 0));
    W.fade(kit, this.test, t, 5.2, 5.7);
    W.slide(kit, this.n, t, 5.5, 6.0, -20, 0); W.count(kit, this.n, t, 5.6, 6.8, 0, 8593, 0, true); W.fade(kit, this.u, t, 6.0, 6.5);
    W.fade(kit, this.mid, t, 7.0, 7.4); W.slide(kit, this.z, t, 7.2, 7.8, 26, 0); W.fade(kit, this.zl, t, 7.6, 8.1);
    W.slide(kit, this.cap, t, 8.4, 9.0, 0, 16);
  },
});
