const { seg, eo, ei, eio, eob, lerp } = kit;
const SU_SX = { raw: 14, lf: 706.2, hf: 1399.5, y: 2092.7 }, SU_Y = 330, SU_S = 380;
kit.scene('sum', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    const c = (k, x, s) => W.crop(kit, 'sum.png', 2773, 730, SU_SX[k], 49.5, 665.3, 665.3, x, SU_Y + (SU_S - s) / 2, s, s);
    this.lf = c('lf', 100, SU_S); this.hf = c('hf', 580, SU_S); this.y = c('y', 1060, SU_S); this.raw = c('raw', 1510, 320);
    this.hf.style.backgroundColor = 'var(--ground)';
    this.slotY = kit.h('<div style="position:absolute;left:1060px;top:330px;width:380px;height:380px;box-sizing:border-box;border:2px dashed var(--rule)"></div>');
    this.gl = c('lf', 100, SU_S); this.gh = c('hf', 580, SU_S);
    this.gh.style.mixBlendMode = 'multiply';
    L.append(this.slotY, this.lf, this.hf, this.raw, this.y, this.gl, this.gh);
    this.plus = kit.h('<p class="op" style="left:506px;top:476px">+</p>');
    this.eq = kit.h('<p class="op" style="left:990px;top:476px">=</p>');
    L.append(this.plus, this.eq);
    this.labs = [kit.h('<p class="lab tr" style="font-weight:700">ŷ<sub style="font-size:.6em">LF</sub> (transformer)</p>'), kit.h('<p class="lab cn" style="font-weight:700">ŷ<sub style="font-size:.6em">HF</sub> (CNN)</p>'), kit.h('<p class="lab" style="color:var(--second);font-weight:700">ŷ, the denoised frame</p>'), kit.h('<p class="lab">raw frame t</p>')];
    [100, 580, 1060, 1510].forEach((x, i) => { this.labs[i].style.left = x + 'px'; this.labs[i].style.top = (i === 3 ? 318 : 288) + 'px'; L.append(this.labs[i]); });
    this.nums = [kit.h('<p class="big num tr" style="font-size:56px">1,389</p>'), kit.h('<p class="big num cn" style="font-size:56px">+1,820</p>'), kit.h('<p class="big num" style="font-size:56px">3,209</p>'), kit.h('<p class="big num" style="font-size:56px;color:var(--muted)">3,180</p>')];
    [100, 580, 1060, 1510].forEach((x, i) => { this.nums[i].style.left = x + 'px'; this.nums[i].style.top = (i === 3 ? 700 : 734) + 'px'; L.append(this.nums[i]); });
    this.unit = kit.h('<p class="lab" style="left:100px;top:806px">mean ADU inside ROI 7 at the spike (frame 1651)</p>');
    L.append(this.unit);
    this.cap = kit.h('<p class="cap">The steady cell from the transformer, plus the spike from the CNN.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Step 10 · The sum', 'Add the two parts', 'Same crop around ROI 7, at the spike.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 9, 1, 1.02);
    W.slide(kit, this.lf, t, 0.1, 0.9, -80, 0);
    W.fade(kit, this.labs[0], t, 0.4, 0.8);
    W.fade(kit, this.nums[0], t, 0.6, 1.0);
    W.count(kit, this.nums[0], t, 0.6, 1.6, 694, 1389, 0);
    W.fade(kit, this.plus, t, 0.9, 1.2);
    W.slide(kit, this.hf, t, 1.1, 1.9, -80, 0);
    W.fade(kit, this.labs[1], t, 1.4, 1.8);
    W.fade(kit, this.nums[1], t, 1.6, 2.0);
    W.count(kit, this.nums[1], t, 1.6, 2.6, 910, 1820, 0, true);
    W.fade(kit, this.eq, t, 2.2, 2.5);
    W.fade(kit, this.slotY, t, 2.2, 2.6, 3.4, 3.8);
    // both parts travel into the empty slot and become y-hat
    const m1 = eio(seg(t, 2.4, 3.4)), m2 = eio(seg(t, 2.6, 3.6));
    this.gl.style.opacity = ((t > 2.4 ? 0.9 : 0) * (1 - seg(t, 3.2, 3.6))).toFixed(3);
    this.gl.style.transform = 'translate(' + (960 * m1).toFixed(1) + 'px,' + (-40 * Math.sin(m1 * Math.PI)).toFixed(1) + 'px)';
    this.gh.style.opacity = ((t > 2.6 ? 0.9 : 0) * (1 - seg(t, 3.4, 3.8))).toFixed(3);
    this.gh.style.transform = 'translate(' + (480 * m2).toFixed(1) + 'px,' + (-60 * Math.sin(m2 * Math.PI)).toFixed(1) + 'px)';
    const yp = eob(seg(t, 3.2, 3.9), 1.4);
    this.y.style.opacity = eo(seg(t, 3.2, 3.6)).toFixed(3);
    this.y.style.transform = 'scale(' + lerp(0.94, 1, yp).toFixed(4) + ')';
    W.fade(kit, this.labs[2], t, 3.4, 3.8);
    W.fade(kit, this.nums[2], t, 3.5, 3.9);
    W.count(kit, this.nums[2], t, 3.5, 4.6, 1605, 3209, 0);
    W.slide(kit, this.raw, t, 4.8, 5.6, 60, 0);
    W.fade(kit, this.labs[3], t, 5.0, 5.4);
    W.fade(kit, this.nums[3], t, 5.2, 5.6);
    W.count(kit, this.nums[3], t, 5.2, 6.2, 1590, 3180, 0);
    W.fade(kit, this.unit, t, 4.2, 4.6);
    W.slide(kit, this.cap, t, 6.0, 6.6, 0, 16);
  },
});