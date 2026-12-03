const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('stages', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    const hatch = '<defs><pattern id="stg-h" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" style="fill:#e8e8e8"/><rect width="3" height="8" style="fill:#9a9a9a"/></pattern></defs>';
    const grid = (x, y, k) => '<rect x="' + x + '" y="' + y + '" width="150" height="150" style="fill:#fff;stroke:var(--rule);stroke-width:3"/><rect x="' + (x + 75 - k * 5) + '" y="' + (y + 75 - k * 5) + '" width="' + k * 10 + '" height="' + k * 10 + '" fill="url(#stg-h)" style="stroke:var(--second);stroke-width:3"/><rect x="' + (x + 70) + '" y="' + (y + 70) + '" width="10" height="10" style="fill:var(--accent)"/>';
    let strip = ''; for (let i = 0; i < 9; i++) strip += i === 4 ? '<rect x="' + (96 + i * 30) + '" y="800" width="26" height="36" fill="url(#stg-h)" style="stroke:var(--second);stroke-width:2"/>' : '<rect x="' + (96 + i * 30) + '" y="800" width="26" height="36" style="fill:var(--main)"/>';
    L.append(kit.h('<svg class="art" viewBox="0 0 1920 1080">' + hatch + strip + grid(680 + 170, 740, 3) + grid(1264 + 170, 740, 9) + '</svg>'));
    const cols = [['STAGE A', 'The time part, alone', 'It learns to predict a frame from its neighbouring frames.', 'pred_A_ep5.png', 'var(--main)', 'box'], ['STAGE A2', 'The picture part joins', 'The CNN looks around each pixel, with a 3 × 3 square hidden.', 'pred_A2_ep2.png', 'var(--cnn)', 'box c'], ['STAGE B', 'The cell checks switch on', 'The hidden square grows to 9 × 9.', 'pred_B_ep2.png', 'var(--accent)', 'box']];
    this.h = []; this.p = []; this.f = [];
    cols.forEach(([k, n, d, pic, col, cls], i) => {
      const x = 96 + i * 584;
      const h = kit.h('<div class="' + cls + '" style="left:' + x + 'px;top:230px;width:560px;height:100px;' + (i === 2 ? 'border-color:var(--accent);background:color-mix(in srgb, var(--accent) 9%, var(--ground))' : '') + '"><div class="words" style="left:22px;top:12px;width:516px;gap:2px"><p style="font-size:22px;font-weight:700;letter-spacing:.09em;color:' + col + '">' + k + '</p><p style="font-size:32px;font-weight:700">' + n + '</p></div></div>');
      const p = W.crop(kit, pic, 320, 320, 0, 0, 320, 320, x + 150, 340, 260, 260, 'px');
      const f = kit.h('<p class="sub" style="position:absolute;left:' + x + 'px;top:620px;width:560px;margin:0;font-size:29px;line-height:1.3;color:var(--second)">' + d + '</p>');
      L.append(h, p, f); this.h.push(h); this.p.push(p); this.f.push(f);
    });
    [['frame t left out', 96], ['hidden square: 3 \u00d7 3', 850], ['hidden square: 9 \u00d7 9', 1434]].forEach(([tx, x]) => L.append(kit.h('<p class="lab" style="left:' + x + 'px;top:900px;font-size:24px">' + tx + '</p>')));
    this.cap = kit.h('<p class="cap">Same frame, same cell: the prediction gets sharper at each stage. <b>Nothing is frozen</b> along the way.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Training · three stages', 'Training happens in three stages');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.4);
    W.push(kit, this.layer, t, 12, 1, 1.012);
    [0.8, 4.4, 8.0].forEach((a, i) => { W.slide(kit, this.h[i], t, a, a + 0.6, 0, 24); W.slide(kit, this.p[i], t, a + 0.5, a + 1.1, 0, 24); W.slide(kit, this.f[i], t, a + 1.1, a + 1.7, 0, 16); });
    W.slide(kit, this.cap, t, 10.6, 11.2, 0, 16);
  },
});
