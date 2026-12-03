const { seg, eo, eio, eob, lerp } = kit;
// viewport on the stage, the frame inside it (raw px x 3.2)
const PA_VX = 171, PA_VY = 262, PA_VW = 1578, PA_VH = 632, PA_FX = 40, PA_FY = 28, PA_K = 3.2;
const PA_PC = [PA_FX + 274 * PA_K, PA_FY + 82 * PA_K];
kit.scene('patches', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.vp = kit.h('<div style="position:absolute;left:' + PA_VX + 'px;top:' + PA_VY + 'px;width:' + PA_VW + 'px;height:' + PA_VH + 'px;overflow:hidden"></div>');
    g.append(this.vp);
    this.cam = kit.h('<div style="position:absolute;left:0;top:0;width:' + PA_VW + 'px;height:' + PA_VH + 'px;transform-origin:0 0"></div>');
    this.vp.append(this.cam);
    this.frame = W.crop(kit, 'raw_full.png', 936, 360, 0, 0, 936, 360, PA_FX, PA_FY, 468 * PA_K, 180 * PA_K, 'px');
    this.cam.append(this.frame);
    let s = '<svg style="position:absolute;left:' + PA_FX + 'px;top:' + PA_FY + 'px;width:' + (468 * PA_K) + 'px;height:' + (180 * PA_K) + 'px;overflow:visible" viewBox="0 0 468 180" preserveAspectRatio="none">';
    s += '<rect class="patches-pad" x="-6" y="-6" width="480" height="192" style="fill:none;stroke:var(--muted);stroke-width:2;stroke-dasharray:8 6;vector-effect:non-scaling-stroke"/>';
    for (let k = 1; k <= 29; k++) s += '<line class="patches-v" x1="' + (16 * k - 6) + '" x2="' + (16 * k - 6) + '" y1="0" y2="0" style="stroke:var(--grid);stroke-width:1.4;vector-effect:non-scaling-stroke"/>';
    for (let k = 1; k <= 11; k++) s += '<line class="patches-h" y1="' + (16 * k - 6) + '" y2="' + (16 * k - 6) + '" x1="0" x2="0" style="stroke:var(--grid);stroke-width:1.4;vector-effect:non-scaling-stroke"/>';
    s += '<g class="patches-roi"><rect x="266" y="74" width="16" height="16" style="fill:none;stroke:var(--amber);stroke-width:4;vector-effect:non-scaling-stroke"/></g></svg>';
    this.svg = kit.h(s);
    this.cam.append(this.svg);
    this.vl = [...this.svg.querySelectorAll('.patches-v')];
    this.hl = [...this.svg.querySelectorAll('.patches-h')];
    this.pad = this.svg.querySelector('.patches-pad');
    this.roi = this.svg.querySelector('.patches-roi');
    this.roiLab = kit.h('<p class="lab" style="left:' + (PA_VX + PA_FX + 252 * PA_K) + 'px;top:' + (PA_VY + PA_FY + 74 * PA_K - 52) + 'px;color:var(--amber);font-weight:700;background:color-mix(in srgb, var(--second) 72%, transparent);padding:2px 10px;border-radius:6px">ROI 7</p>');
    g.append(this.roiLab);
    // the crisp 16 x 16 patch that the zoom lands on
    const cx = PA_VX + PA_VW / 2, cy = PA_VY + PA_VH / 2;
    this.patch = W.crop(kit, 'filter_math.png', 1530, 977, 32, 42, 285, 285, cx - 179, cy - 179, 358, 358, 'px');
    g.append(this.patch);
    let p = '<svg class="art" viewBox="0 0 1920 1080"><g class="patches-px">';
    for (let k = 1; k < 16; k++) { const o = (358 * k / 16).toFixed(1); p += '<path d="M' + (cx - 179) + ' ' + (cy - 179 + +o) + 'h358 M' + (cx - 179 + +o) + ' ' + (cy - 179) + 'v358" style="stroke:color-mix(in srgb, var(--ground) 30%, transparent);stroke-width:1.2"/>'; }
    p += '<rect x="' + (cx - 179) + '" y="' + (cy - 179) + '" width="358" height="358" style="fill:none;stroke:var(--amber);stroke-width:5"/></g></svg>';
    this.pxg = kit.h(p);
    g.append(this.pxg);
    this.pxgrid = this.pxg.querySelector('.patches-px');
    this.cap1 = kit.h('<p class="cap"><b class="num patches-n">360</b> patches of 16 × 16 pixels in every frame (here frame t−1)</p>');
    this.cap2 = kit.h('<p class="cap">ROI 7’s patch: <b>16 × 16 = 256</b> pixel values</p>');
    g.append(this.cap1, this.cap2);
    this.n = this.cap1.querySelector('.patches-n');
    this.head = W.head(kit, 'Step 2 · Transformer: patches', 'Each frame is cut into small patches', '180 × 468 px, edges copied out to 192 × 480: a grid of 12 × 30 patches.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.4);
    // grid lines drop and sweep in
    this.vl.forEach((l, k) => { l.setAttribute('y2', (180 * eio(seg(t, 0.7 + k * 0.035, 1.4 + k * 0.035))).toFixed(1)); });
    this.hl.forEach((l, k) => { l.setAttribute('x2', (468 * eio(seg(t, 1.3 + k * 0.08, 2.3 + k * 0.08))).toFixed(1)); });
    this.pad.style.opacity = eo(seg(t, 2.6, 3.2));
    W.fade(kit, this.cap1, t, 0.9, 1.5, 7.3, 7.7);
    W.count(kit, this.n, t, 0.9, 3.0, 180, 360, 0);
    // ROI 7's patch
    const r = eob(seg(t, 3.3, 3.9), 1.8);
    this.roi.style.opacity = eo(seg(t, 3.3, 3.6));
    this.roi.setAttribute('transform', 'translate(274 82) scale(' + lerp(2.4, 1, r).toFixed(3) + ') translate(-274 -82)');
    W.fade(kit, this.roiLab, t, 3.6, 4.0, 4.5, 4.8);
    // zoom: the patch centre comes to the middle and grows to 358 px
    const z = eio(seg(t, 4.5, 7.2)), zz = Math.exp(lerp(0, Math.log(7), z));
    const fx = lerp(PA_VW / 2, PA_PC[0], z), fy = lerp(PA_VH / 2, PA_PC[1], z);
    this.cam.style.transform = 'translate(' + (PA_VW / 2 - fx * zz).toFixed(2) + 'px,' + (PA_VH / 2 - fy * zz).toFixed(2) + 'px) scale(' + zz.toFixed(4) + ')';
    this.vp.style.opacity = (1 - 0.88 * eo(seg(t, 7.6, 8.4))).toFixed(3);
    this.patch.style.opacity = eo(seg(t, 7.0, 7.6)).toFixed(3);
    this.patch.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 7.6, 10))).toFixed(4) + ')';
    this.pxgrid.style.opacity = eo(seg(t, 7.9, 8.7)).toFixed(3);
    this.pxgrid.setAttribute('transform', 'translate(960 578) scale(' + lerp(1, 1.02, eio(seg(t, 7.6, 10))).toFixed(4) + ') translate(-960 -578)');
    W.slide(kit, this.cap2, t, 7.9, 8.5, 0, 16);
  },
});