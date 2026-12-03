const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('results', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    const cx = [580, 960, 1290];
    const hd = ['background noise<br>(lower is cleaner)', 'spike height kept<br>(1 = fully kept)', 'spike detectability<br>(higher is better)'];
    hd.forEach((h, i) => L.append(kit.h('<p class="lab" style="left:' + cx[i] + 'px;top:224px;color:var(--second);font-size:25px;line-height:1.25;white-space:normal;width:340px"><b>' + h + '</b></p>')));
    const rows = [['Raw recording', '552', '—', '1.27', [552, 552, 0], 0], ['DenCell, hand outlines', '10.4', '0.90', '59.7', [552, 0, 1.27], 1], ['DenCell, automatic (NMF) outlines', '9.1', '0.95', '76.8', [552, 0, 1.27], 1]];
    this.r = []; this.v = []; this.b = [];
    rows.forEach(([n, a, b, c, st, hot], i) => {
      const y = 300 + i * 132;
      const row = kit.h('<div style="position:absolute;left:0;top:0;width:1920px;height:1080px"><div class="box ' + (hot ? '' : 'c') + '" style="left:96px;top:' + y + 'px;width:1728px;height:112px;' + (hot ? 'border-color:var(--accent);background:color-mix(in srgb, var(--accent) 7%, var(--ground))' : 'border-color:var(--rule);background:var(--faint)') + '"></div>' +
        '<p class="lab" style="left:122px;top:' + (y + 26) + 'px;width:420px;white-space:normal;font-size:27px;line-height:1.2;color:var(--second)"><b>' + n + '</b></p>' +
        '<p class="big num rs-v" style="left:' + cx[0] + 'px;top:' + (y + 28) + 'px;font-size:52px">' + a + '</p><p class="big num rs-v" style="left:' + cx[1] + 'px;top:' + (y + 28) + 'px;font-size:52px">' + b + '</p>' +
        '<p class="big num rs-v" style="left:' + cx[2] + 'px;top:' + (y + 28) + 'px;font-size:52px;color:' + (hot ? 'var(--accent)' : 'var(--second)') + '">' + c + '</p>' +
        '<div class="rs-b" data-v="' + c + '" style="position:absolute;left:1560px;top:' + (y + 44) + 'px;height:24px;width:0;border-radius:6px;background:' + (hot ? 'var(--accent)' : 'var(--muted)') + '"></div></div>');
      L.append(row); this.r.push(row); this.b.push(row.querySelector('.rs-b'));
      this.v.push(...row.querySelectorAll('.rs-v'));
    });
    this.note = kit.h('<p class="lab" style="left:96px;top:716px;width:1700px;white-space:normal;font-size:28px;line-height:1.3">Tested on a recording the model <b>never saw</b> in training (acquisition 17, 33 spikes). Detectability = typical spike height ÷ background noise.</p>');
    L.append(this.note);
    this.cap = kit.h('<p class="cap">Noise falls about <b>50-fold</b>, the spikes are kept, and they become far easier to detect.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Result', 'On a recording it never trained on');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.4);
    W.push(kit, this.layer, t, 10, 1, 1.01);
    this.r.forEach((r, i) => W.slide(kit, r, t, 0.8 + i * 1.4, 1.4 + i * 1.4, 0, 20));
    const rows = [[552, 552, 0, 0, 0, 0], [552, 10.4, 0, 0.9, 1.27, 59.7], [552, 9.1, 0, 0.95, 1.27, 76.8]];
    rows.forEach(([n0, n1, k0, k1, d0, d1], i) => {
      const a = 1.2 + i * 1.4, b = a + 1.4, vs = this.v.slice(i * 3, i * 3 + 3);
      if (i === 0) { vs[0].textContent = '552'; vs[2].textContent = '1.27'; } else { W.count(kit, vs[0], t, a, b, n0, n1, 1); W.count(kit, vs[1], t, a, b, k0, k1, 2); W.count(kit, vs[2], t, a, b, d0, d1, 1); }
      this.b[i].style.width = (eo(seg(t, a, b)) * parseFloat(this.b[i].dataset.v) / 76.8 * 240).toFixed(1) + 'px';
    });
    W.fade(kit, this.note, t, 5.4, 6.0);
    W.slide(kit, this.cap, t, 6.6, 7.2, 0, 16);
  },
});
