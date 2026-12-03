const { seg, eo, eio, eob, lerp } = kit;
const IN_F = ['raw_m4.png', 'raw_m3.png', 'raw_m2.png', 'raw_m1.png', 'raw_t.png', 'raw_p1.png', 'raw_p2.png', 'raw_p3.png', 'raw_p4.png'];
const IN_S = 168, IN_X0 = 124, IN_Y = 400, IN_TS = 140, IN_TX0 = 258, IN_TY = 292;
kit.scene('input', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    this.boxT = kit.h('<div class="box input-tbox" style="left:222px;top:262px;width:1476px;height:262px"></div>');
    this.boxC = kit.h('<div class="box c input-cbox" style="left:520px;top:600px;width:880px;height:214px"></div>');
    this.layer.append(this.boxT, this.boxC);
    this.slot = kit.h('<div style="position:absolute;left:890px;top:292px;width:140px;height:140px;box-sizing:border-box;border:3px dashed var(--main);border-radius:4px;display:flex;align-items:center;justify-content:center"><p class="lab" style="position:static;font-size:30px;color:var(--main)">not seen</p></div>');
    this.layer.append(this.slot);
    this.tiles = IN_F.map((n, i) => { const e = W.crop(kit, n, 320, 320, 0, 0, 320, 320, IN_X0 + i * (IN_S + 20), IN_Y, IN_S, IN_S); e.style.transformOrigin = '0 0'; this.layer.append(e); return e; });
    this.labs = [kit.h('<p class="lab">t−4</p>'), kit.h('<p class="lab">t−3</p>'), kit.h('<p class="lab">t−2</p>'), kit.h('<p class="lab">t−1</p>'), kit.h('<p class="lab" style="color:var(--cnn);font-weight:700">t</p>'), kit.h('<p class="lab">t+1</p>'), kit.h('<p class="lab">t+2</p>'), kit.h('<p class="lab">t+3</p>'), kit.h('<p class="lab">t+4</p>')];
    this.labs.forEach((e, i) => { e.style.left = (IN_X0 + i * (IN_S + 20)) + 'px'; e.style.top = (IN_Y + IN_S + 14) + 'px'; e.style.width = IN_S + 'px'; e.style.textAlign = 'center'; this.layer.append(e); });
    this.time = kit.h('<p class="lab" style="left:1640px;top:350px">time →</p>');
    this.layer.append(this.time);
    this.tLab = kit.h('<p class="lab" style="left:258px;top:456px;font-size:30px;color:var(--second)"><b style="color:var(--main)">Transformer</b>  sees the 8 frames around t, never frame t</p>');
    this.cLab = kit.h('<div class="words" style="left:740px;top:636px;width:630px;gap:8px"><p style="font-size:34px;font-weight:700;color:var(--cnn)">Blind-spot CNN</p><p class="sub" style="font-size:30px;color:var(--second)">sees frame t, but never a pixel’s own 9 × 9 square</p></div>');
    this.layer.append(this.tLab, this.cLab);
    this.eq = kit.h('<div class="words" style="left:96px;top:856px;width:900px;gap:10px"><p class="big" style="position:static">ŷ = <span class="tr">ŷ<sub style="font-size:.5em">LF</sub></span> + <span class="cn">ŷ<sub style="font-size:.5em">HF</sub></span></p><p class="sub" style="font-size:30px">the denoised frame = the transformer’s part + the CNN’s part</p></div>');
    this.wt = kit.h('<div class="words" style="left:1130px;top:856px;width:700px;gap:10px"><p class="big num input-n" style="position:static">7.8 M weights</p><p class="sub" style="font-size:30px">transformer 7.70 M (its decoder 7.1 M) · CNN 0.10 M</p></div>');
    g.append(this.eq, this.wt);
    this.n = this.wt.querySelector('.input-n');
    this.head = W.head(kit, 'Step 1 · What goes in', 'Nine frames go in, and split two ways');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.4);
    W.push(kit, this.layer, t, 12, 1, 1.02);
    const q0 = 2.8;
    this.tiles.forEach((e, i) => {
      const pin = eob(seg(t, -0.2 + i * 0.07, 0.9 + i * 0.07), 1.5);
      const enter = (1 - pin) * (1100 + i * 30);
      const a = q0 + (i === 4 ? 0 : 0.25 + Math.abs(i - 4) * 0.05);
      const qx = eo(seg(t, a, a + 1.3)), qy = eio(seg(t, a, a + 1.3));
      const bx = IN_X0 + i * (IN_S + 20);
      const tx = i === 4 ? 556 : IN_TX0 + i * 158, ty = i === 4 ? 630 : IN_TY, ts = i === 4 ? 150 : IN_TS;
      const s = lerp(1, ts / IN_S, qy);
      e.style.transform = 'translate(' + (lerp(bx, tx, qx) - bx + enter).toFixed(1) + 'px,' + (lerp(IN_Y, ty, qy) - IN_Y).toFixed(1) + 'px) scale(' + s.toFixed(4) + ')';
      e.style.opacity = Math.min(1, seg(t, -0.2 + i * 0.07, 0.4 + i * 0.07)).toFixed(3);
      const hl = eo(seg(t, 2.0 + Math.abs(i - 4) * 0.06, 2.5 + Math.abs(i - 4) * 0.06));
      const col = i === 4 ? 'var(--cnn)' : 'var(--main)';
      e.style.boxShadow = '0 0 0 ' + (5 / s).toFixed(1) + 'px color-mix(in srgb, ' + col + ' ' + Math.round(hl * 100) + '%, transparent), 0 10px 28px rgba(0,0,0,.16)';
    });
    this.labs.forEach((e, i) => { W.fade(kit, e, t, 0.6 + i * 0.05, 1.1 + i * 0.05, 2.6, 3.0); });
    W.fade(kit, this.time, t, 1.2, 1.7, 2.6, 3.0);
    [this.boxT, this.boxC].forEach((b, i) => {
      const p = eob(seg(t, 3.7 + i * 0.25, 4.5 + i * 0.25), 1.6);
      b.style.opacity = eo(seg(t, 3.7 + i * 0.25, 4.1 + i * 0.25)).toFixed(3);
      b.style.transform = 'scale(' + lerp(0.94, 1, p).toFixed(4) + ')';
    });
    const sp = eob(seg(t, 4.5, 5.2), 1.7);
    this.slot.style.opacity = eo(seg(t, 4.5, 4.9)).toFixed(3);
    this.slot.style.transform = 'scale(' + lerp(0.6, 1, sp).toFixed(4) + ')';
    W.slide(kit, this.tLab, t, 5.0, 5.6, 26, 0);
    W.slide(kit, this.cLab, t, 5.6, 6.2, 26, 0);
    W.slide(kit, this.eq, t, 7.0, 7.7, 0, 20);
    W.slide(kit, this.wt, t, 8.6, 9.3, 0, 20);
    W.count(kit, this.n, t, 8.6, 9.8, 3.9, 7.8, 1, false, ' M weights');
  },
});