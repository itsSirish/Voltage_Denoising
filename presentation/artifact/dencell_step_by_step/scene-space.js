const { seg, eo, ei, eio, eob, lerp } = kit;
const SP_SX = [14.0, 707.3, 1399.5, 2093.8], SP_SY = [44.1, 341.3], SP_W = 432, SP_H = 166;
kit.scene('space', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    this.frames = [];
    this.panels = [];
    for (let i = 0; i < 8; i++) {
      const c = i % 4, r = Math.floor(i / 4), x = 60 + c * (SP_W + 24), y = 344 + r * 240;
      const f = kit.h('<div style="position:absolute;left:' + x + 'px;top:' + y + 'px;width:' + SP_W + 'px;height:' + SP_H + 'px;box-sizing:border-box;border:2px solid var(--rule);background:var(--faint)"></div>');
      const p = W.crop(kit, 'attn_space.png', 2773, 611, SP_SX[c], SP_SY[r], 665.3, 255.2, x, y, SP_W, SP_H);
      this.frames.push(f); this.panels.push(p);
      L.append(f, p);
    }
    this.labs = [kit.h('<p class="lab">block 1 · head 1</p>'), kit.h('<p class="lab">block 1 · head 2</p>'), kit.h('<p class="lab">block 1 · head 3</p>'), kit.h('<p class="lab">block 1 · head 4</p>'), kit.h('<p class="lab">block 2 · head 1</p>'), kit.h('<p class="lab">block 2 · head 2</p>'), kit.h('<p class="lab">block 2 · head 3</p>'), kit.h('<p class="lab">block 2 · head 4</p>')];
    this.labs.forEach((e, i) => { e.style.left = (60 + (i % 4) * (SP_W + 24)) + 'px'; e.style.top = (304 + Math.floor(i / 4) * 240) + 'px'; L.append(e); });
    this.cap = kit.h('<p class="cap">Each frame’s 360 tokens read one another. Every head looks somewhere different.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Step 5 · Transformer: attention in space', 'Then each patch looks across its own frame', 'Where ROI 7’s patch (blue box) looks: brighter = more weight; white outlines are cells.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 10, 1, 1.02);
    this.frames.forEach((f, i) => W.fade(kit, f, t, 0.2 + i * 0.05, 0.6 + i * 0.05));
    this.panels.forEach((p, i) => {
      const a = 0.7 + i * 0.72, r = eio(seg(t, a, a + 1.1));
      p.style.opacity = t > a ? 1 : 0;
      p.style.clipPath = r >= 1 ? 'none' : 'circle(' + (r * 115).toFixed(2) + '% at 58.2% 45.6%)';
      p.style.transform = 'scale(' + lerp(1.06, 1, eo(seg(t, a, a + 1.4))).toFixed(4) + ')';
      W.fade(kit, this.labs[i], t, a, a + 0.4);
    });
    W.slide(kit, this.cap, t, 6.6, 7.2, 0, 16);
  },
});