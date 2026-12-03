const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('cnnwhy', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    const F = 'channel_map_explain.png', IW = 1904, IH = 655;
    // part 1: a feature map is one of the 32 numbers, at every pixel
    this.bars = W.crop(kit, F, IW, IH, 30, 58, 630, 590, 96, 320, 520, 487, 'fig');
    this.q = W.crop(kit, F, IW, IH, 728, 58, 522, 522, 720, 330, 420, 420);
    this.s = W.crop(kit, F, IW, IH, 1371, 58, 522, 522, 1240, 330, 420, 420);
    L.append(this.bars, this.q, this.s);
    this.l1 = [kit.h('<p class="lab" style="left:96px;top:262px;width:540px;white-space:normal;font-size:24px;color:var(--second)">the 32 numbers at the pink pixel, spike frame (feature 19 in pink)</p>'), kit.h('<p class="lab" style="left:720px;top:290px;font-size:24px;color:var(--second)">feature 19 at every pixel: quiet</p>'), kit.h('<p class="lab sp" style="left:1240px;top:290px;font-size:24px;font-weight:700">feature 19 at every pixel: spike</p>')];
    L.append(...this.l1);
    this.cur = kit.h('<div style="position:absolute;left:0;top:0;width:18px;height:18px;box-sizing:border-box;border:4px solid var(--amber)"></div>');
    L.append(this.cur);
    // part 2: what feature 19 tracks
    this.prof = W.crop(kit, 'ch19_profile.png', 1320, 462, 0, 0, 1320, 462, 96, 300, 1100, 385, 'fig');
    L.append(this.prof);
    this.pl = kit.h('<p class="lab" style="left:96px;top:262px;font-size:26px;color:var(--second)">Along a line through ROI 7, spike frame: <b>raw brightness around each pixel</b> (grey) and <b class="sp">feature 19</b></p>');
    L.append(this.pl);
    this.r = [kit.h('<div class="words" style="left:1260px;top:330px;width:560px;gap:6px"><p class="lab" style="position:static;white-space:normal;color:var(--second)">How well each feature follows the brightness around each pixel (r):</p></div>'), kit.h('<p class="chip sp" style="left:1260px;top:440px;border-color:var(--accent)">feature 19: r = 0.62</p>'), kit.h('<p class="chip cn" style="left:1260px;top:510px">feature 27: 0.87</p>'), kit.h('<p class="chip cn" style="left:1260px;top:572px">feature 16: 0.84</p>'), kit.h('<p class="chip cn" style="left:1530px;top:510px">feature 4: 0.83</p>'), kit.h('<p class="chip cn" style="left:1530px;top:572px">feature 20: 0.79</p>')];
    L.append(...this.r);
    this.caps = [kit.h('<p class="cap">A feature map is one of the 32 numbers, worked out at every pixel. Feature 19 tracks “how bright the surroundings are right now”.</p>'), kit.h('<p class="cap">At a spike the whole cell brightens, so for every pixel inside it the surroundings are bright: the map lights up in the cell’s shape.</p>')];
    g.append(...this.caps);
    this.head = W.head(kit, 'Step 8d · CNN: why maps light up', 'Why a feature map shows the spiking cell');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 15, 1, 1.01);
    const o1 = [7.0, 7.5];
    this.bars.style.opacity = ((t > 0.4 ? 1 : 0) * (1 - ei(seg(t, o1[0], o1[1])))).toFixed(3);
    this.bars.style.clipPath = 'inset(' + ((1 - eio(seg(t, 0.4, 1.4))) * 100).toFixed(1) + '% 0 0 0)';
    this.l1.forEach((e, i) => W.fade(kit, e, t, [0.5, 1.8, 3.6][i], [0.9, 2.2, 4.0][i], o1[0], o1[1]));
    const p1 = seg(t, 1.9, 3.5), p2 = seg(t, 3.7, 5.5);
    this.q.style.opacity = ((t > 1.9 ? 1 : 0) * (1 - ei(seg(t, o1[0], o1[1])))).toFixed(3);
    this.q.style.clipPath = W.raster(p1, 12);
    this.s.style.opacity = ((t > 3.7 ? 1 : 0) * (1 - ei(seg(t, o1[0], o1[1])))).toFixed(3);
    this.s.style.clipPath = W.raster(p2, 12);
    const act = p2 > 0 ? p2 : p1, x0 = p2 > 0 ? 1240 : 720, on = (p1 > 0 && p1 < 1) || (p2 > 0 && p2 < 1);
    const qq = act * 12, r = Math.min(11, Math.floor(qq));
    this.cur.style.opacity = on ? 1 : 0;
    this.cur.style.transform = 'translate(' + (x0 + (qq - Math.floor(qq)) * 420 - 9).toFixed(1) + 'px,' + (330 + (r + 0.5) * 35 - 9).toFixed(1) + 'px)';
    W.slide(kit, this.caps[0], t, 2.4, 3.0, 0, 16); this.caps[0].style.opacity *= 1 - ei(seg(t, o1[0], o1[1]));
    // part 2
    this.prof.style.opacity = t > 7.6 ? 1 : 0;
    this.prof.style.clipPath = 'inset(0 ' + ((1 - eio(seg(t, 7.6, 9.6))) * 100).toFixed(1) + '% 0 0)';
    W.fade(kit, this.pl, t, 7.6, 8.1);
    this.r.forEach((e, i) => W.slide(kit, e, t, 9.4 + i * 0.3, 9.9 + i * 0.3, 24, 0));
    W.slide(kit, this.caps[1], t, 11.2, 11.8, 0, 16);
  },
});