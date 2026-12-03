const { seg, eo, ei, eio, eob, lerp } = kit;
const CP_RY = [65, 542], CP_BY = [52, 528], CP_Y = [310, 650];
kit.scene('cnnpix', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    const F = 'cnn_one_pixel.png', IW = 1974, IH = 971;
    this.cols = [[], [], [], [], []];
    for (let r = 0; r < 2; r++) {
      this.cols[0].push(W.crop(kit, F, IW, IH, 10, CP_RY[r], 354, 353, 150, CP_Y[r], 300, 300));
      this.cols[1].push(W.crop(kit, F, IW, IH, 437, CP_RY[r], 354, 353, 470, CP_Y[r], 300, 300));
      this.cols[2].push(W.crop(kit, F, IW, IH, 840, CP_BY[r], 440, 410, 790, CP_Y[r] - 10, 322, 300, 'fig'));
      this.cols[4].push(W.crop(kit, F, IW, IH, 1610, CP_RY[r], 354, 353, 1520, CP_Y[r], 300, 300, 'fig'));
    }
    this.cols[3] = [kit.h('<div class="words" style="left:1150px;top:380px;width:340px;gap:4px"><p class="lab" style="position:static;color:var(--second)">④ fusion adds</p><p class="big num cn fusion-q" style="position:static;font-size:60px">+96 ADU</p></div>'), kit.h('<div class="words" style="left:1150px;top:720px;width:340px;gap:4px"><p class="lab" style="position:static;color:var(--second)">④ fusion adds</p><p class="big num sp" style="position:static;font-size:60px">+2,079 ADU</p></div>')];
    this.cols.forEach(c => L.append(...c));
    this.n = this.cols[3].map(e => e.children[1]);
    this.heads = [kit.h('<p class="lab" style="left:150px;top:246px;width:300px;white-space:normal;font-size:22px;color:var(--second)">① predict the pink pixel; its 9 × 9 square is hidden</p>'), kit.h('<p class="lab" style="left:470px;top:246px;width:300px;white-space:normal;font-size:22px;color:var(--second)">② what it uses: the pixels around (bright = used more)</p>'), kit.h('<p class="lab" style="left:790px;top:246px;width:330px;white-space:normal;font-size:22px;color:var(--second)">③ a summary of the surroundings: 32 numbers</p>'), kit.h('<p class="lab" style="left:1150px;top:246px;width:330px;white-space:normal;font-size:22px;color:var(--second)">④ the fusion network turns them into one number</p>'), kit.h('<p class="lab" style="left:1520px;top:246px;width:300px;white-space:normal;font-size:22px;color:var(--second)">⑤ done at every pixel → ŷ<sub>HF</sub> (pink = adds)</p>')];
    L.append(...this.heads);
    this.rows = [kit.h('<p class="lab" style="left:40px;top:440px;transform:rotate(-90deg);transform-origin:50% 50%;width:140px;text-align:center;color:var(--second);font-weight:700">quiet frame</p>'), kit.h('<p class="lab sp" style="left:40px;top:780px;transform:rotate(-90deg);transform-origin:50% 50%;width:140px;text-align:center;font-weight:700">spike frame</p>')];
    L.append(...this.rows);
    this.cap = kit.h('<p class="cap">Same steps, same weights. At the spike the surroundings are bright, the 32 numbers change, and fusion adds +2,079 ADU instead of +96.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Step 8c · CNN: one pixel', 'Follow one pixel through the CNN');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 12, 1, 1.01);
    this.rows.forEach((e, i) => { e.style.opacity = eo(seg(t, 0.3 + i * 0.2, 0.7 + i * 0.2)).toFixed(3); });
    const A = [0.6, 2.2, 3.8, 5.4, 7.0];
    this.cols.forEach((c, k) => {
      W.fade(kit, this.heads[k], t, A[k], A[k] + 0.4);
      c.forEach((e, r) => {
        const a = A[k] + r * 0.25;
        if (k === 2) { e.style.opacity = t > a ? 1 : 0; e.style.clipPath = 'inset(' + ((1 - eio(seg(t, a, a + 0.9))) * 100).toFixed(1) + '% 0 0 0)'; }
        else W.slide(kit, e, t, a, a + 0.6, 30, 0);
      });
    });
    W.count(kit, this.n[0], t, 5.5, 6.4, 48, 96, 0, true, ' ADU');
    W.count(kit, this.n[1], t, 5.75, 6.8, 1040, 2079, 0, true, ' ADU');
    W.slide(kit, this.cap, t, 8.4, 9.0, 0, 16);
  },
});