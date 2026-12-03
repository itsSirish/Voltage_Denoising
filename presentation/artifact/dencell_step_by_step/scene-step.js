const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('step', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    // A: compare with the raw frame
    this.a = [W.crop(kit, 'step_before.png', 320, 320, 0, 0, 320, 320, 110, 300, 300, 300), W.crop(kit, 'raw_t.png', 320, 320, 0, 0, 320, 320, 500, 300, 300, 300), W.crop(kit, 'step_error.png', 320, 320, 0, 0, 320, 320, 890, 300, 300, 300, 'fig')];
    L.append(...this.a);
    this.aOps = [kit.h('<p class="op" style="left:432px;top:400px">−</p>'), kit.h('<p class="op" style="left:822px;top:400px">=</p>')];
    this.aLabs = [kit.h('<p class="lab" style="left:110px;top:260px;color:var(--second);font-weight:700">prediction ŷ</p>'), kit.h('<p class="lab" style="left:500px;top:260px">raw frame y (the target)</p>'), kit.h('<p class="lab" style="left:890px;top:260px">error ŷ − y (blue −, red +)</p>')];
    this.err = kit.h('<div class="words" style="left:890px;top:618px;width:520px;gap:2px"><p class="lab" style="position:static;color:var(--second)">mean |error| <b class="num step-e">557</b> ADU</p><p class="lab" style="position:static">mostly noise that no model can predict</p></div>');
    L.append(...this.aOps, ...this.aLabs, this.err);
    this.en = this.err.querySelector('.step-e');
    this.loss = kit.h('<div class="words" style="left:1300px;top:400px;width:520px;gap:8px"><p class="chip" style="position:static;align-self:flex-start;border-color:var(--second);font-size:40px">loss</p><p class="lab" style="position:static;white-space:normal">one number: how wrong ŷ is (this step: the pixel loss only)</p></div>');
    L.append(this.loss);
    // D: the prediction changes after one update
    this.d = [W.crop(kit, 'step_before.png', 320, 320, 0, 0, 320, 320, 110, 300, 300, 300), W.crop(kit, 'step_change.png', 320, 320, 0, 0, 320, 320, 560, 300, 300, 300, 'fig'), W.crop(kit, 'step_after.png', 320, 320, 0, 0, 320, 320, 1010, 300, 300, 300)];
    this.dLabs = [kit.h('<p class="lab" style="left:110px;top:260px;color:var(--second)">before</p>'), kit.h('<p class="lab" style="left:560px;top:260px">how much it changed</p>'), kit.h('<p class="lab" style="left:1010px;top:260px;color:var(--second);font-weight:700">after one update</p>')];
    this.dArr = [kit.h('<p class="op" style="left:440px;top:400px;font-size:56px">→</p>'), kit.h('<p class="op" style="left:890px;top:400px;font-size:56px">→</p>')];
    this.chg = kit.h('<div class="words" style="left:560px;top:618px;width:640px;gap:2px"><p class="lab" style="position:static;color:var(--second)">moves by <b class="num step-m">47</b> ADU on average</p><p class="lab" style="position:static">at most <span class="num step-x">237</span> ADU in this crop</p></div>');
    this.note = kit.h('<div class="words" style="left:1400px;top:300px;width:420px"><p class="sub" style="font-size:26px;line-height:1.35">Shown honestly: this step used the pixel loss only, and as the first step of a fresh optimizer it is larger than a typical mid-training step.</p></div>');
    L.append(...this.d, ...this.dLabs, ...this.dArr, this.chg, this.note);
    this.mn = this.chg.querySelector('.step-m'); this.mx = this.chg.querySelector('.step-x');
    this.caps = [kit.h('<p class="cap">Next, the blame for this error is sent back through every part (next scene). After one update by AdamW:</p>'), kit.h('<p class="cap">Real training repeats this for every batch.</p>')];
    g.append(...this.caps);
    this.head = W.head(kit, 'Training · one real step', 'Compare with the raw frame', 'One update of DenCell, with the real numbers from that step.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 12, 1, 1.01);
    const oA = [5.4, 5.9];
    this.a.forEach((e, i) => {
      const a = 0.1 + i * 0.6;
      if (i < 2) { W.slide(kit, e, t, a, a + 0.7, 0, 40); e.style.opacity *= 1 - ei(seg(t, oA[0], oA[1])); return; }
      const sh = eio(seg(t, 3.6, 4.4));
      e.style.opacity = ((t > 1.3 ? 1 : 0) * (1 - seg(t, 4.1, 4.4))).toFixed(3);
      e.style.clipPath = 'inset(0 ' + ((1 - eio(seg(t, 1.3, 2.3))) * 100).toFixed(2) + '% 0 0)';
      e.style.transform = 'translate(' + (sh * 410).toFixed(1) + 'px,' + (sh * -60).toFixed(1) + 'px) scale(' + lerp(1, 0.2, sh).toFixed(3) + ')';
    });
    this.aOps.forEach((e, i) => W.fade(kit, e, t, 0.6 + i * 0.6, 0.9 + i * 0.6, oA[0], oA[1]));
    this.aLabs.forEach((e, i) => W.fade(kit, e, t, 0.3 + i * 0.6, 0.7 + i * 0.6, oA[0], oA[1]));
    W.fade(kit, this.err, t, 2.3, 2.8, oA[0], oA[1]);
    W.count(kit, this.en, t, 2.3, 3.3, 278, 557, 0);
    W.slide(kit, this.loss, t, 4.1, 4.7, 20, 0); this.loss.style.opacity *= 1 - ei(seg(t, oA[0], oA[1]));
    W.fade(kit, this.caps[0], t, 4.6, 5.1, 6.4, 6.8);
    this.d.forEach((e, i) => W.slide(kit, e, t, 6.0 + i * 0.6, 6.7 + i * 0.6, 0, 40));
    this.dLabs.forEach((e, i) => W.fade(kit, e, t, 6.2 + i * 0.6, 6.6 + i * 0.6));
    this.dArr.forEach((e, i) => W.fade(kit, e, t, 6.5 + i * 0.6, 6.8 + i * 0.6));
    W.fade(kit, this.chg, t, 7.0, 7.5);
    W.count(kit, this.mn, t, 7.0, 8.0, 24, 47, 0);
    W.count(kit, this.mx, t, 7.2, 8.2, 118, 237, 0);
    W.slide(kit, this.note, t, 8.4, 9.0, 20, 0);
    W.slide(kit, this.caps[1], t, 9.4, 10.0, 0, 16);
  },
});