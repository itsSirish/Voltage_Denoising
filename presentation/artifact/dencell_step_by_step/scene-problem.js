const { seg, eo, eio, eob, lerp } = kit;
const PB_F = ['raw_m4.png', 'raw_m3.png', 'raw_m2.png', 'raw_m1.png', 'raw_t.png', 'raw_p1.png', 'raw_p2.png', 'raw_p3.png', 'raw_p4.png'];
const PB_X = 1230, PB_Y = 110, PB_S = 580, PB_K = 580 / 320;
kit.scene('problem', {
  async init(kit) {
    await Promise.all(PB_F.map(n => kit.assets.image(n)));
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.view = kit.h('<div class="layer problem-view"></div>');
    g.append(this.view);
    this.frames = PB_F.map(n => { const e = W.crop(kit, n, 320, 320, 0, 0, 320, 320, PB_X, PB_Y, PB_S, PB_S); this.view.append(e); return e; });
    this.view.append(kit.h('<svg class="art" viewBox="0 0 1920 1080"><g class="problem-ring"><ellipse cx="165" cy="156" rx="50" ry="52" style="fill:none;stroke:var(--amber);stroke-width:2.4;stroke-dasharray:7 5"/></g></svg>'));
    this.ring = this.view.querySelector('.problem-ring');
    this.roiLab = kit.h('<p class="lab" style="left:1560px;top:226px;color:var(--amber);font-weight:700;background:color-mix(in srgb, var(--second) 72%, transparent);padding:2px 10px;border-radius:6px">ROI 7</p>');
    this.spike = kit.h('<p class="chip sp" style="left:1626px;top:416px;border-color:var(--accent)">spike</p>');
    this.view.append(this.roiLab, this.spike);
    // the little time strip under the viewer, with a playhead
    this.minis = PB_F.map((n, i) => { const e = W.crop(kit, n, 320, 320, 0, 0, 320, 320, 1232 + i * 65, 728, 56, 56); this.view.append(e); return e; });
    this.head = kit.h('<div style="position:absolute;left:1226px;top:722px;width:62px;height:62px;box-sizing:border-box;border:4px solid var(--amber);border-radius:4px"></div>');
    this.view.append(this.head);
    this.view.append(kit.h('<p class="lab" style="left:1232px;top:794px">t−4</p>'), kit.h('<p class="lab" style="left:1499px;top:794px;color:var(--second);font-weight:700">t</p>'), kit.h('<p class="lab" style="left:1752px;top:794px">t+4</p>'));
    this.flab = kit.h('<p class="lab num" style="left:1232px;top:846px;color:var(--second)">frame 1651</p>');
    this.view.append(this.flab);
    // title block
    this.words = kit.h('<div class="words" style="left:96px;top:118px;width:1060px"><p class="tag">Voltage imaging · a held-out recording</p><h1 class="line" style="font-size:100px">How DenCell works</h1><p class="sub">Two-photon voltage imaging at 440 frames per second (Run12). This recording, acq 17, was never used for training.</p></div>');
    g.append(this.words);
    // noise versus spike
    this.l1 = kit.h('<p class="lab" style="left:96px;top:520px">Noise in one pixel, σ</p>');
    this.b1 = kit.h('<div style="position:absolute;left:96px;top:566px;width:430px;height:44px;border-radius:4px;transform-origin:0 50%;background:color-mix(in srgb, var(--second) 45%, var(--ground))"></div>');
    this.n1 = kit.h('<p class="lab num" style="left:546px;top:569px;font-size:34px;color:var(--second);font-weight:700">552 ADU</p>');
    this.l2 = kit.h('<p class="lab" style="left:96px;top:650px">A typical spike</p>');
    this.b2 = kit.h('<div style="position:absolute;left:96px;top:696px;width:559px;height:44px;border-radius:4px;transform-origin:0 50%;background:var(--accent)"></div>');
    this.n2 = kit.h('<p class="lab num sp" style="left:675px;top:699px;font-size:34px;font-weight:700">≈ 1.3 × noise</p>');
    this.cap = kit.h('<div class="words" style="left:96px;top:800px;width:1040px"><p class="sub" style="color:var(--second);font-size:36px">So in one raw frame, a spike barely stands out.</p></div>');
    g.append(this.l1, this.b1, this.n1, this.l2, this.b2, this.n2, this.cap);
  },
  render(t, kit) {
    W.push(kit, this.view, t, 10, 1, 1.025);
    const k = this.words.children;
    k[0].style.opacity = eo(seg(t, -1.6, -1.0));
    kit.TextFx.fadeFromRight(k[1], t, -1.5);
    k[2].style.opacity = eo(seg(t, -0.9, -0.1));
    // the movie: hold on frame t, play t-4 ... t+4 at two frames a second, back to t
    const idx = t < 1.8 ? 4 : t < 6.3 ? Math.min(8, Math.floor((t - 1.8) / 0.5)) : 4;
    this.frames.forEach((e, i) => { e.style.opacity = i === idx ? 1 : 0; });
    this.head.style.transform = 'translateX(' + (idx * 65) + 'px)';
    this.flab.textContent = 'frame ' + (1647 + idx) + (idx === 4 ? '  ·  t, the spike' : '');
    const s = lerp(1.3, 1, eob(seg(t, -0.6, 0.5), 1.6));
    this.ring.setAttribute('transform', 'translate(' + PB_X + ' ' + PB_Y + ') scale(' + PB_K + ') translate(165 156) scale(' + s.toFixed(3) + ') translate(-165 -156)');
    this.ring.style.opacity = eo(seg(t, -0.6, 0.1));
    this.roiLab.style.opacity = eo(seg(t, -0.2, 0.4));
    this.spike.style.opacity = idx === 4 ? (t < 1.8 ? eo(seg(t, 0.6, 1.0)) : 1) : 0;
    // noise bar, then spike bar
    this.l1.style.opacity = eo(seg(t, 3.6, 4.1));
    const p1 = eio(seg(t, 3.8, 4.9));
    this.b1.style.transform = 'scaleX(' + p1.toFixed(3) + ')';
    W.fade(kit, this.n1, t, 4.3, 4.8);
    W.count(kit, this.n1, t, 3.9, 4.9, 276, 552, 0, false, ' ADU');
    this.l2.style.opacity = eo(seg(t, 5.0, 5.5));
    const p2 = eio(seg(t, 5.2, 6.3));
    this.b2.style.transform = 'scaleX(' + p2.toFixed(3) + ')';
    W.fade(kit, this.n2, t, 5.9, 6.4);
    this.n2.textContent = '≈ ' + W.fmt(lerp(0.7, 1.3, eo(seg(t, 5.3, 6.3))), 1) + ' × noise';
    W.slide(kit, this.cap, t, 7.0, 7.7, 0, 18);
  },
});