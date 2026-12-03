const { seg, eo, ei, eio, eob, lerp } = kit;
const NA_SX = [49, 533, 1501, 1985], NA_X = (i) => 140 + i * 420;
kit.scene('notavg', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.tiles = NA_SX.map((x, i) => W.crop(kit, 'not_avg.png', 2459, 1022, x + 17, 548, 424, 424, NA_X(i), 300, 380, 380));
    L.append(...this.tiles);
    this.labs = [kit.h('<p class="lab" style="color:var(--second)">raw frame t</p>'), kit.h('<p class="lab" style="color:var(--second)">plain mean of 8 frames</p>'), kit.h('<p class="lab tr" style="font-weight:700">transformer alone</p>'), kit.h('<p class="lab" style="color:var(--second);font-weight:700">full DenCell</p>')];
    this.labs.forEach((e, i) => { e.style.left = NA_X(i) + 'px'; e.style.top = '258px'; L.append(e); });
    this.noise = [kit.h('<p class="lab">noise σ <b class="num">552</b> ADU</p>'), kit.h('<p class="lab">noise σ ≈ <b class="num">195</b> (552/√8)</p>'), kit.h('<p class="lab">noise σ <b class="num">5</b> ADU</p>')];
    this.noise.forEach((e, i) => { e.style.left = NA_X(i) + 'px'; e.style.top = '704px'; L.append(e); });
    this.nb = this.noise.map(e => e.querySelector('b'));
    this.spike = [kit.h('<p class="lab">spike kept <b class="num">1.00</b> (reference)</p>'), kit.h('<p class="lab">spike kept <b class="num">0.47</b></p>'), kit.h('<p class="lab">spike kept <b class="num">0.60</b></p>'), kit.h('<p class="lab">spike kept <b class="num" style="color:var(--accent)">1.03</b></p>')];
    this.spike.forEach((e, i) => { e.style.left = NA_X(i) + 'px'; e.style.top = (i === 3 ? 704 : 754) + 'px'; L.append(e); });
    this.sb = this.spike.map(e => e.querySelector('b'));
    this.ul = kit.h('<svg class="art" viewBox="0 0 1920 1080"><path class="notavg-ul" pathLength="1" d="M1430 748 q60 -6 120 -2 t96 4" style="fill:none;stroke:var(--accent);stroke-width:5;stroke-linecap:round;stroke-dasharray:1 1"/></svg>');
    L.append(this.ul);
    this.ulp = this.ul.querySelector('.notavg-ul');
    this.cap = kit.h('<p class="cap">Averaging 8 frames cuts the noise but halves the spike. The transformer cleans far more; with the CNN, DenCell keeps the whole spike.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Check · not just an average', 'It is not an average of the 8 frames', 'Frame t at the spike, cell ROI 7 (dashed).');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 9, 1, 1.02);
    this.tiles.forEach((e, i) => {
      const a = 0.2 + i * 0.3, p = eob(seg(t, a, a + 0.8), 1.4);
      e.style.opacity = Math.min(1, seg(t, a, a + 0.3)).toFixed(3);
      e.style.transform = 'translateX(' + ((1 - p) * 60).toFixed(1) + 'px)';
      W.fade(kit, this.labs[i], t, a + 0.2, a + 0.6);
    });
    // noise falls
    this.noise.forEach((e, i) => W.slide(kit, e, t, 1.6 + i * 0.3, 2.1 + i * 0.3, 0, 12));
    this.nb[1].textContent = W.fmt(lerp(552, 195, eo(seg(t, 1.9, 3.0))), 0);
    this.nb[2].textContent = W.fmt(lerp(195, 5, eo(seg(t, 2.2, 3.4))), 0);
    // spike kept
    this.spike.forEach((e, i) => W.slide(kit, e, t, 3.6 + i * 0.3, 4.1 + i * 0.3, 0, 12));
    this.sb[1].textContent = W.fmt(lerp(1, 0.47, eo(seg(t, 3.9, 4.9))), 2);
    this.sb[2].textContent = W.fmt(lerp(0.47, 0.60, eo(seg(t, 4.2, 5.2))), 2);
    this.sb[3].textContent = W.fmt(lerp(0.6, 1.03, eo(seg(t, 4.5, 5.6))), 2);
    this.ulp.style.strokeDashoffset = (1 - eio(seg(t, 5.7, 6.3))).toFixed(3);
    W.slide(kit, this.cap, t, 5.9, 6.5, 0, 16);
  },
});