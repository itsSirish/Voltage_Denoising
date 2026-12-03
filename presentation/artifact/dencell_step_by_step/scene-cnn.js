const { seg, eo, ei, eio, eob, lerp } = kit;
const CN_T = [120, 330, 480], CN_PX = [367, 564];
const CN_CHX = [139.4, 471.2, 804.1, 1135.8, 1467.6, 1800.4, 2132.2, 2464.0];
const CN_HF = [1400, 400, 400];
kit.scene('cnn', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    // frame t, one pixel and its hidden 9 x 9 square (zoom stays inside the tile)
    this.clip = kit.h('<div style="position:absolute;left:0;top:0;width:1920px;height:1080px;clip-path:inset(' + CN_T[1] + 'px ' + (1920 - CN_T[0] - CN_T[2]) + 'px ' + (1080 - CN_T[1] - CN_T[2]) + 'px ' + CN_T[0] + 'px)"></div>');
    this.zoom = kit.h('<div style="position:absolute;left:0;top:0;width:1920px;height:1080px"></div>');
    L.append(this.clip); this.clip.append(this.zoom);
    this.zoom.append(W.crop(kit, 'raw_t.png', 320, 320, 0, 0, 320, 320, CN_T[0], CN_T[1], CN_T[2], CN_T[2], 'px'));
    this.zoom.append(kit.h('<svg class="art" viewBox="0 0 1920 1080"><defs><pattern id="cnn-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" style="fill:color-mix(in srgb, var(--cnnl) 92%, transparent)"/><path d="M0 0V6" style="stroke:var(--cnn);stroke-width:1.6"/></pattern></defs><g class="cnn-hole"><rect x="-27" y="-27" width="54" height="54" fill="url(#cnn-hatch)" style="stroke:var(--cnn);stroke-width:2"/><rect x="-3" y="-3" width="6" height="6" style="fill:var(--accent);stroke:var(--ground);stroke-width:1"/></g></svg>'));
    this.hole = this.zoom.querySelector('.cnn-hole');
    this.tLab = kit.h('<p class="lab" style="left:120px;top:822px;color:var(--second);font-weight:700">frame t</p>');
    L.append(this.tLab);
    // 32 features (8 shown), as a deck of maps
    this.deck = [];
    for (let i = 7; i >= 0; i--) { const e = W.crop(kit, 'cnn_channels.png', 2784, 715, CN_CHX[i], 396.6, 304.8, 304.8, 700 + i * 24, 540 - i * 20, 260, 260); e.style.outline = '2px solid var(--cnn)'; this.deck[i] = e; L.append(e); }
    this.deckLab = kit.h('<div class="words" style="left:700px;top:820px;width:560px;gap:4px"><p class="lab cn" style="position:static;font-weight:700;white-space:normal">48 filters, 4 more layers, 4 rotations → 32 features (numbers) at every pixel (8 maps shown)</p><p class="lab" style="position:static;font-size:20px">each built from small 3 × 3 filters stacked 5 deep</p></div>');
    L.append(this.deckLab);
    // fusion, then y-hat HF at every pixel
    this.net = kit.h('<svg class="art" viewBox="0 0 1920 1080">' + W.net('cnn', [{ x: 1230, n: 6 }, { x: 1290, n: 5 }, { x: 1350, n: 1 }], 520, 700, 6, 'var(--cnn)') + '</svg>');
    L.append(this.net);
    this.netLab = kit.h('<p class="lab cn" style="left:1220px;top:716px;font-weight:700">fusion</p>');
    this.hfFrame = kit.h('<div style="position:absolute;left:' + CN_HF[0] + 'px;top:' + CN_HF[1] + 'px;width:' + CN_HF[2] + 'px;height:' + CN_HF[2] + 'px;box-sizing:border-box;border:2px dashed var(--cnn)"></div>');
    this.hf = W.crop(kit, 'fusion_diagram.png', 2356, 808, 1779, 121, 566, 566, CN_HF[0], CN_HF[1], CN_HF[2], CN_HF[2], 'fig');
    this.hfLab = kit.h('<p class="lab cn" style="left:1400px;top:812px;font-weight:700">ŷ<sub>HF</sub>, one prediction per pixel</p>');
    L.append(this.netLab, this.hfFrame, this.hf, this.hfLab);
    this.steps = [kit.h('<p class="sub" style="position:absolute;left:96px;top:236px;margin:0;color:var(--second)">① One pixel of frame t. It and its 9 × 9 square are hidden.</p>'), kit.h('<p class="sub" style="position:absolute;left:96px;top:236px;margin:0;color:var(--second)">② Small learned filters slide across the whole frame; at every pixel they look only at the surroundings.</p>'), kit.h('<p class="sub" style="position:absolute;left:96px;top:236px;margin:0;color:var(--second)">③ That gives, at every pixel, 32 features: 32 numbers, each a different way of describing the surroundings.</p>'), kit.h('<p class="sub" style="position:absolute;left:96px;top:236px;margin:0;color:var(--second)">④ Fusion turns the 32 numbers into a prediction for that pixel, for every pixel: ŷ<sub>HF</sub>.</p>')];
    g.append(...this.steps);
    this.head = W.head(kit, 'Step 8 · Blind-spot CNN', 'The CNN looks around every pixel');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 14, 1, 1.01);
    const S = [0.2, 3.3, 7.0, 10.0, 99];
    this.steps.forEach((e, i) => W.fade(kit, e, t, S[i], S[i] + 0.4, S[i + 1] - 0.3, S[i + 1]));
    // 1: zoom in on the pixel and hide its square; 2: zoom out, the hidden square slides over the whole frame
    const z = eio(seg(t, 0.5, 1.6)) * (1 - eio(seg(t, 2.6, 3.3)));
    this.zoom.style.transformOrigin = CN_PX[0] + 'px ' + CN_PX[1] + 'px';
    this.zoom.style.transform = 'scale(' + lerp(1, 2.4, z).toFixed(4) + ')';
    W.fade(kit, this.tLab, t, 0.2, 0.6);
    const scan = (a, b) => { const p = seg(t, a, b); if (p <= 0 || p >= 1) return null; const rows = 6, q = p * rows, r = Math.floor(q); return [CN_T[0] + 27 + (q - r) * (CN_T[2] - 54), CN_T[1] + 40 + r * (CN_T[2] - 80) / (rows - 1)]; };
    const pos = scan(3.6, 6.8) || scan(10.8, 13.4) || CN_PX;
    const hs = eob(seg(t, 1.1, 1.6), 1.6);
    this.hole.style.opacity = eo(seg(t, 1.0, 1.3)).toFixed(3);
    this.hole.setAttribute('transform', 'translate(' + pos[0].toFixed(1) + ' ' + pos[1].toFixed(1) + ') scale(' + lerp(0.2, 1, hs).toFixed(3) + ')');
    // 3: the deck of maps
    this.deck.forEach((e, i) => { const a = 7.2 + (7 - i) * 0.12; W.slide(kit, e, t, a, a + 0.6, 140, 0); });
    W.fade(kit, this.deckLab, t, 8.0, 8.5);
    // 4: fusion, then y-hat HF fills in, pixel by pixel, while the hidden square sweeps frame t again
    W.fade(kit, this.net, t, 10.1, 10.6); W.fade(kit, this.netLab, t, 10.3, 10.7);
    W.fade(kit, this.hfFrame, t, 10.4, 10.8);
    this.hf.style.opacity = t > 10.8 ? 1 : 0;
    this.hf.style.clipPath = W.raster(seg(t, 10.8, 13.4), 6);
    W.fade(kit, this.hfLab, t, 11.0, 11.5);
  },
});