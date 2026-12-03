const { seg, eo, ei, eio, eob, lerp } = kit;
const BA_F = ['raw_m4.png', 'raw_m3.png', 'raw_m2.png', 'raw_m1.png', 'raw_t.png', 'raw_p1.png', 'raw_p2.png', 'raw_p3.png', 'raw_p4.png'];
kit.scene('batch', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    // 8 windows of 9 frames: one real window shown in each card for the look of it
    this.cards = [];
    for (let i = 0; i < 8; i++) {
      const x = 96 + (i % 4) * 440, y = 300 + Math.floor(i / 4) * 120;
      const c = kit.h('<div style="position:absolute;left:' + x + 'px;top:' + y + 'px;width:420px;height:100px;box-sizing:border-box;border:2px solid var(--rule);border-radius:10px;background:var(--faint)"></div>');
      BA_F.forEach((n, k) => { c.append(kit.h('<div style="position:absolute;left:' + (12 + k * 44) + 'px;top:30px;width:40px;height:56px;border-radius:3px;background:color-mix(in srgb, var(--second) ' + (k === 4 ? 85 : 60) + '%, var(--ground))"></div>')); });
      if (i % 3 === 0) c.append(kit.h('<p class="lab sp" style="left:12px;top:2px;font-size:20px;font-weight:700">contains a spike</p>'));
      L.append(c); this.cards.push(c);
    }
    this.bLab = kit.h('<div class="words" style="left:96px;top:556px;width:1720px;gap:6px"><p class="lab" style="position:static;color:var(--second);font-size:30px;white-space:normal"><b>One step = a batch of 8 windows</b>, each 9 full frames (192 × 480), from recordings acq 1–16. Acq 17 is held out.</p><p class="lab" style="position:static;font-size:28px;white-space:normal">Windows that contain a spike are drawn 4× more often.</p></div>');
    L.append(this.bLab);
    this.st = [kit.h('<div class="box" style="left:96px;top:680px;width:540px;padding:16px 20px;height:auto"><p style="margin:0;font-size:32px;font-weight:700;color:var(--main)">Stage A</p><p class="sub" style="font-size:26px;color:var(--second)">transformer only · pixel loss · 6 epochs · learning rate 2e-4</p></div>'), kit.h('<div class="box c" style="left:666px;top:680px;width:540px;padding:16px 20px;height:auto"><p style="margin:0;font-size:32px;font-weight:700;color:var(--cnn)">Stage A2</p><p class="sub" style="font-size:26px;color:var(--second)">+ CNN (3 × 3 hole) · pixel loss · 3 short epochs · learning rate 5e-5</p></div>'), kit.h('<div class="box" style="left:1236px;top:680px;width:584px;padding:16px 20px;height:auto;border-color:var(--accent);background:color-mix(in srgb, var(--accent) 8%, var(--ground))"><p style="margin:0;font-size:32px;font-weight:700;color:var(--accent)">Stage B</p><p class="sub" style="font-size:26px;color:var(--second)">+ cell terms (masks) · 9 × 9 hole · learning rate 1e-4 on a 10-epoch schedule, stopped after epoch 2</p></div>')];
    L.append(...this.st);
    this.cap = kit.h('<p class="cap"><b>Nothing is frozen in any stage.</b></p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Training · where the examples come from', 'Each step trains on a batch', 'Training uses recordings acq 1–16; acq 17, shown in this film, is never trained on.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 15, 1, 1.01);
    this.cards.forEach((c, i) => { const a = 0.6 + i * 0.25, p = eob(seg(t, a, a + 0.7), 1.4); c.style.opacity = Math.min(1, seg(t, a, a + 0.3)).toFixed(3); c.style.transform = 'translate(' + ((1 - p) * 120).toFixed(1) + 'px,' + ((1 - p) * -30).toFixed(1) + 'px)'; });
    W.slide(kit, this.bLab, t, 2.8, 3.4, 0, 16);
    this.st.forEach((e, i) => W.slide(kit, e, t, 6.0 + i * 0.8, 6.6 + i * 0.8, 0, 30));
    W.slide(kit, this.cap, t, 9.0, 9.6, 0, 16);
  },
});