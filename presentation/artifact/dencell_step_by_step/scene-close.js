const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('close', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.img = W.crop(kit, 'sum.png', 2773, 730, 2092.7, 49.5, 665.3, 665.3, 1340, 250, 480, 480);
    L.append(this.img);
    this.ring = kit.h('<svg class="art" viewBox="0 0 1920 1080"><ellipse class="close-roi" cx="1590" cy="485" rx="70" ry="72" style="fill:none;stroke:var(--amber);stroke-width:3;stroke-dasharray:8 6"/></svg>');
    L.append(this.ring);
    this.roi = this.ring.querySelector('.close-roi');
    this.imgLab = kit.h('<p class="lab" style="left:1340px;top:748px;color:var(--second)">ŷ for frame 1651: ROI 7 at the spike</p>');
    L.append(this.imgLab);
    this.words = kit.h('<div class="words" style="left:96px;top:96px;width:1160px;gap:30px">' +
      '<h2 class="line close-title" style="font-size:96px">DenCell</h2>' +
      '<p class="close-row" style="font-size:36px;line-height:1.3"><b style="color:var(--main)">Transformer</b>  reads the 8 frames around t, never t → ŷ<sub style="font-size:.6em">LF</sub>, the steady cell</p>' +
      '<p class="close-row" style="font-size:36px;line-height:1.3"><b style="color:var(--cnn)">Blind-spot CNN</b>  reads frame t, with each pixel’s own 9 × 9 square hidden</p>' +
      '<p class="close-row" style="font-size:36px;line-height:1.3"><b style="color:var(--cnn)">Fusion</b>  one tiny network per pixel decides how much to add → ŷ<sub style="font-size:.6em">HF</sub>, the spike</p>' +
      '<p class="close-row" style="font-size:36px;line-height:1.3"><b>Sum</b>  ŷ = ŷ<sub style="font-size:.6em">LF</sub> + ŷ<sub style="font-size:.6em">HF</sub></p>' +
      '<p class="close-row" style="font-size:36px;line-height:1.3"><b style="color:var(--accent)">Training</b>  compare with the raw frame, send the blame back, nudge every weight, repeat</p>' +
      '</div>');
    L.append(this.words);
    this.title = this.words.querySelector('.close-title');
    this.rows = [...this.words.querySelectorAll('.close-row')];
  },
  render(t, kit) {
    W.push(kit, this.layer, t, 13, 1, 1.02);
    kit.TextFx.fadeFromRight(this.title, t, -0.2);
    this.rows.forEach((r, i) => W.slide(kit, r, t, 0.6 + i * 0.75, 1.2 + i * 0.75, 30, 0));
    W.slide(kit, this.img, t, 0.2, 1.1, 40, 0);
    const rp = eob(seg(t, 1.0, 1.6), 1.6);
    this.roi.style.opacity = eo(seg(t, 1.0, 1.3));
    this.roi.setAttribute('transform', 'translate(1590 485) scale(' + lerp(1.3, 1, rp).toFixed(3) + ') translate(-1590 -485)');
    W.fade(kit, this.imgLab, t, 1.2, 1.6);
  },
});