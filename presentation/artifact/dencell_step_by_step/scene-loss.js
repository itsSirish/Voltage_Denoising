const { seg, eo, ei, eio, eob, lerp } = kit;
kit.scene('loss', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    // 11 x 11 pixels: a pink pixel, a hidden (hatched) square around it
    const X = 96, Y = 350, C = 30, N = 11;
    const svg = '<svg class="art" viewBox="0 0 1920 1080"><defs><pattern id="loss-grid" width="' + C + '" height="' + C + '" patternUnits="userSpaceOnUse" x="' + X + '" y="' + Y + '"><rect width="' + C + '" height="' + C + '" style="fill:#ffffff;stroke:var(--rule);stroke-width:2"/></pattern>' +
      '<pattern id="loss-hatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" style="fill:color-mix(in srgb, var(--second) 10%, var(--ground))"/><rect width="4" height="12" style="fill:color-mix(in srgb, var(--second) 30%, var(--ground))"/></pattern></defs>' +
      '<rect class="loss-board" x="' + X + '" y="' + Y + '" width="' + N * C + '" height="' + N * C + '" fill="url(#loss-grid)"/>' +
      '<rect class="loss-hide" x="' + (X + 3 * C) + '" y="' + (Y + 3 * C) + '" width="' + 5 * C + '" height="' + 5 * C + '" fill="url(#loss-hatch)" style="stroke:var(--second);stroke-width:3"/>' +
      '<rect class="loss-px" x="' + (X + 5 * C) + '" y="' + (Y + 5 * C) + '" width="' + C + '" height="' + C + '" style="fill:var(--accent);stroke:var(--second);stroke-width:3"/></svg>';
    L.append(kit.h(svg));
    this.board = L.querySelector('.loss-board'); this.hide = L.querySelector('.loss-hide'); this.px = L.querySelector('.loss-px');
    this.l0 = kit.h('<p class="lab" style="left:96px;top:296px;color:var(--second)"><b class="sp">one pixel</b> to guess</p>');
    this.l1 = kit.h('<p class="lab" style="left:96px;top:696px;color:var(--second)"><b>hidden</b> from the model</p>');
    this.t = [W.crop(kit, 'raw_t.png', 320, 320, 0, 0, 320, 320, 560, 330, 240, 240, 'px'), W.crop(kit, 'pred_B_ep2.png', 320, 320, 0, 0, 320, 320, 860, 330, 240, 240, 'px'), W.crop(kit, 'step_error.png', 320, 320, 0, 0, 320, 320, 1160, 330, 240, 240, 'fig')];
    this.tl = [kit.h('<p class="lab" style="left:560px;top:588px;color:var(--second)"><b>measured</b> (noisy)</p>'), kit.h('<p class="lab" style="left:860px;top:588px;color:var(--second)"><b>the guess</b></p>'), kit.h('<p class="lab" style="left:1160px;top:588px;color:var(--second)"><b>difference</b></p>')];
    this.ops = [kit.h('<p class="op" style="left:816px;top:410px">vs</p>'), kit.h('<p class="op" style="left:1116px;top:410px">=</p>')];
    this.ops[0].style.fontSize = '40px'; this.ops[0].style.top = '430px'; this.ops[0].style.left = '806px';
    this.lo = kit.h('<p class="lab" style="left:560px;top:296px;color:var(--second)">Same frame, every pixel</p>');
    this.five = kit.h('<div class="words" style="left:1450px;top:330px;width:380px;gap:10px"><p class="big sp" style="position:static;font-size:84px">up to 5×</p><p class="sub" style="font-size:28px;line-height:1.3;color:var(--second)">Pixels at a spike count more, so spikes are not smoothed away.</p></div>');
    L.append(this.l0, this.l1, ...this.t, ...this.tl, ...this.ops, this.lo, this.five);
    const cap = (h) => kit.h('<p class="cap">' + h + '</p>');
    this.caps = [cap('<b>Guess each pixel without looking at it</b>, using only its surroundings: the blind spot.'), cap('<b>Compare the guess</b> with the measured, noisy frame. No clean answer is needed.'), cap('The noise in a pixel <b>cannot be guessed</b> from its neighbours, so the best guess is the clean signal.')];
    g.append(...this.caps);
    this.head = W.head(kit, 'Training · how it is graded', 'Grading without a clean answer');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.4);
    W.push(kit, this.layer, t, 14, 1, 1.015);
    W.fade(kit, this.board, t, 0.4, 0.9);
    W.fade(kit, this.px, t, 1.1, 1.5); W.fade(kit, this.l0, t, 1.2, 1.7);
    W.fade(kit, this.hide, t, 2.2, 2.8); W.fade(kit, this.l1, t, 2.6, 3.1);
    W.fade(kit, this.caps[0], t, 1.0, 1.6, 5.0, 5.5);
    W.fade(kit, this.lo, t, 5.4, 5.9);
    this.t.forEach((e, i) => { W.slide(kit, e, t, 5.6 + i * 0.7, 6.2 + i * 0.7, 0, 22); W.fade(kit, this.tl[i], t, 5.9 + i * 0.7, 6.4 + i * 0.7); });
    W.fade(kit, this.ops[0], t, 6.0, 6.5); W.fade(kit, this.ops[1], t, 6.8, 7.2);
    W.fade(kit, this.caps[1], t, 5.8, 6.4, 9.2, 9.7);
    W.fade(kit, this.caps[2], t, 9.8, 10.4);
    W.slide(kit, this.five, t, 11.2, 11.9, 26, 0);
  },
});
