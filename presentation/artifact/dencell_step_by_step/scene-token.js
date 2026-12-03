const { seg, eo, ei, eio, eob, lerp } = kit;
// real: ROI 7's patch in frame t-1, its 96 numbers after each step of the encoder
const TK = [[-0.165,-2.331,3.524,-0.47,2.313,1.995,1.609,-1.438,-2.66,2.083,0.233,-0.724,-0.581,0.653,0.728,-1.381,2.278,2.38,0.595,-0.177,0.564,3.738,0.411,2.274,1.794,-2.519,-4.015,-0.33,1.487,-1.016,0.653,2.269,-0.578,-0.032,-0.252,-2.024,5.025,-3.554,5.711,0.276,3.168,0.944,5.482,3.275,0.271,-1.937,0.557,2.221,-2.644,2.702,0.962,2.107,0.256,-1.681,-0.152,2.164,0.144,0.571,1.724,-1.895,1.228,7.26,-2.556,3.346,3.497,-0.393,2.609,2.725,2.659,2.248,2.885,-4.78,0.017,-0.571,0.43,-2.636,0.535,0.109,-0.23,-0.21,-2.566,4.164,1.821,-1.172,3.513,-0.39,-0.491,-2.255,0.526,5.032,2.713,-2.005,1.988,2.188,2.107,4.726],[-0.334,-1.85,4.868,-0.458,2.026,1.087,1.083,-0.623,-1.38,1.848,-0.551,0.834,-1.398,0.322,0.955,1.31,2.225,2.449,0.29,0.224,0.517,4.205,-0.331,1.084,2.549,-2.274,-3.529,-0.002,0.612,0.331,0.397,2.582,-1.545,-1.14,-0.873,-3.203,4.722,-4.953,5.723,0.602,3.224,1.722,4.894,2.867,-0.357,-1.164,0.185,1.095,-2.399,2.048,1.941,2.472,-0.241,-2.082,0.691,2.414,0.389,2.055,0.911,-1.707,2.118,7.67,-2.992,2.145,2.582,0.049,1.307,1.516,3.258,1.637,3.509,-4.702,-1.211,0.794,-0.345,-3.271,0.63,-0.126,-0.602,-1.085,-2.562,5.24,1.709,-0.158,3.658,0.32,-0.402,-1.626,0.147,4.776,3.78,-0.434,3.13,2.177,3.316,4.088],[-0.343,-1.822,4.895,-0.174,1.947,1.149,1.249,-0.71,-1.416,2.092,-0.393,0.86,-1.241,0.451,0.917,1.196,2.217,2.517,0.6,0.29,0.621,4.208,-0.27,0.919,2.722,-2.167,-3.254,0.101,0.595,0.608,0.496,2.513,-1.539,-0.993,-0.762,-3.352,4.634,-4.942,5.532,0.653,3.176,1.892,5.019,2.624,-0.355,-1.141,0.096,1.181,-2.181,1.903,2.051,2.58,0.101,-1.884,0.744,2.654,0.361,1.873,0.99,-1.779,2.078,7.537,-3.033,1.905,2.569,0.082,1.066,1.438,3.286,1.43,3.708,-4.79,-1.129,0.628,-0.335,-3.159,0.692,-0.159,-0.855,-0.987,-2.853,5.139,1.59,-0.32,3.373,0.076,-0.661,-1.7,-0.097,4.625,3.558,-0.578,3.06,2.049,3.07,3.705],[-0.166,-1.403,4.862,0.639,1.589,0.831,1.285,-0.382,-1.319,2.035,-0.697,0.701,-1.517,0.499,0.744,1.927,1.906,2.525,0.722,-0.117,0.877,3.866,-0.011,1.124,2.478,-1.783,-3.184,0.217,0.805,1.079,0.846,2.406,-1.156,-0.66,-0.615,-2.512,5.082,-4.545,5.102,0.232,2.74,1.806,4.526,2.439,-0.256,-0.773,-0.208,1.418,-2.195,1.964,2.283,2.257,0.083,-1.695,0.695,2.78,0.044,1.769,0.591,-1.709,1.935,7.573,-3.122,1.886,1.605,0.059,0.877,1.077,3.191,1.517,3.662,-4.66,-0.811,0.592,-0.162,-2.725,1.093,0.347,-0.534,-0.78,-3.02,4.484,1.463,-0.132,3.164,0.276,-0.722,-1.235,0.103,4.325,3.568,-0.199,2.671,2.186,2.943,3.112],[-0.963,-1.491,5.539,-0.186,1.656,0.068,0.917,0.995,-1.387,2.066,-0.872,1.332,-1.277,0.561,0.158,2.746,2.682,3.607,2.385,-0.231,1.023,4.891,-0.351,0.788,3.233,-1.822,-2.08,-0.679,0.202,0.878,0.841,2.365,-2.017,-0.475,-0.449,-2.469,5.207,-4.979,4.953,1.03,2.899,2.906,4.208,2.258,0.325,-0.553,-0.245,1.783,-1.429,1.012,2.915,3.321,0.286,-2.202,1.472,3.28,0.471,2.326,0.692,-1.5,3.065,7.916,-3.293,0.263,0.214,0.669,-0.532,-0.382,3.81,1.93,3.219,-4.686,-2.121,0.927,-0.327,-2.812,-0.126,-0.295,-1.396,-1.664,-2.909,4.413,1.106,1.934,3.438,1.117,-1.373,-1.686,-0.165,4.439,2.846,0.68,2.189,1.759,3.437,2.518],[-1.124,-1.106,5.253,-0.223,1.645,0.177,0.618,0.976,-1.139,2.344,-1.284,1.069,-1.421,0.254,0.088,2.895,2.895,3.592,2.621,0.156,0.973,4.77,-0.305,1.13,3.164,-1.576,-2.168,-0.32,0.334,1.356,1.67,2.51,-2.056,-1.076,-0.211,-2.145,5.4,-4.984,4.575,0.771,2.683,2.628,4.164,1.969,0.492,-0.098,-0.587,1.756,-1.722,1.299,2.983,2.984,0.542,-2.204,1.327,3.154,0.48,2.518,0.485,-1.321,2.697,7.82,-3.525,-0.043,0.193,0.961,-0.432,-0.554,3.679,1.789,3.053,-4.748,-1.943,1.01,-0.307,-2.59,0.04,-0.138,-1.307,-1.318,-3.012,4.859,0.757,1.857,3.158,0.944,-1.315,-1.534,0.097,3.97,3.014,0.362,1.979,2.172,3.505,2.273],[-0.62,-0.79,5.636,0.385,1.057,-0.295,0.274,0.563,-0.613,2.346,-2.079,1.506,-1.618,0.525,-0.379,3.627,2.638,3.62,3.345,-0.372,1.257,4.564,-0.271,1.397,2.633,-0.529,-1.723,-0.096,0.195,2.037,2.1,1.994,-2.405,-1.179,-0.083,-1.464,4.898,-4.575,3.391,0.48,2.506,2.381,3.573,1.595,0.337,0.002,-1.148,1.027,-1.552,1.233,3.243,3.356,1.025,-2.31,1.193,3.454,0.287,2.514,-0.578,-0.533,2.902,7.761,-3.797,-0.576,-0.662,1.037,-0.852,-1.081,3.713,1.815,2.87,-4.376,-1.861,1.27,-0.064,-2.051,-0.114,0.703,-0.838,-1.198,-2.635,4.197,0.902,1.717,2.819,0.665,-1.128,-0.579,0.295,3.744,2.973,1.551,2.114,2.344,3.026,1.549]];
const TK_CH = [7.848, 1.518, 3.132, 6.911, 2.486, 4.571];
const TK_S0 = 2.2, TK_DT = 2.0, TK_X = 96, TK_CW = 18;
const tkCol = (v, k) => { const p = Math.round(Math.min(1, Math.abs(v) / k) * 85); return 'color-mix(in srgb, ' + (v >= 0 ? 'var(--pos)' : 'var(--neg)') + ' ' + p + '%, var(--ground))'; };
kit.scene('token', {
  init(kit) {
    const g = kit.h('<div class="ground"></div>');
    kit.stage.append(g);
    this.layer = kit.h('<div class="layer"></div>');
    g.append(this.layer);
    const L = this.layer;
    let s = '<svg class="art" viewBox="0 0 1920 1080"><g class="token-main">';
    for (let i = 0; i < 96; i++) s += '<rect x="' + (TK_X + i * TK_CW) + '" y="360" width="' + (TK_CW - 1) + '" height="96"/>';
    s += '</g><g class="token-delta">';
    for (let i = 0; i < 96; i++) s += '<rect x="' + (TK_X + i * TK_CW) + '" y="560" width="' + (TK_CW - 1) + '" height="56"/>';
    s += '</g></svg>';
    this.svg = kit.h(s);
    L.append(this.svg);
    this.main = [...this.svg.querySelector('.token-main').children];
    this.dg = this.svg.querySelector('.token-delta');
    this.delta = [...this.dg.children];
    this.d = TK.slice(1).map((r, k) => r.map((v, i) => v - TK[k][i]));
    this.ml = [kit.h('<p class="lab">start: 96 filter scores + position codes</p>'), kit.h('<p class="lab">block 1: + attention in time</p>'), kit.h('<p class="lab">block 1: + attention in space</p>'), kit.h('<p class="lab">block 1: + small network</p>'), kit.h('<p class="lab">block 2: + attention in time</p>'), kit.h('<p class="lab">block 2: + attention in space</p>'), kit.h('<p class="lab">block 2: + small network</p>')];
    this.ml.forEach(e => { e.style.left = '96px'; e.style.top = '314px'; e.style.color = 'var(--second)'; e.style.fontWeight = '700'; L.append(e); });
    this.dl = [kit.h('<p class="lab">+ change from attention in time</p>'), kit.h('<p class="lab">+ change from attention in space</p>'), kit.h('<p class="lab">+ change from the small network</p>'), kit.h('<p class="lab">+ change from attention in time</p>'), kit.h('<p class="lab">+ change from attention in space</p>'), kit.h('<p class="lab">+ change from the small network</p>')];
    this.dl.forEach(e => { e.style.left = '96px'; e.style.top = '520px'; e.style.color = 'var(--accent)'; e.style.fontWeight = '700'; L.append(e); });
    this.dnote = kit.h('<p class="lab" style="left:96px;top:626px;font-size:22px">the change, drawn 3× stronger so it shows</p>');
    L.append(this.dnote);
    // size of each change, real
    this.bars = TK_CH.map((v, k) => kit.h('<div style="position:absolute;left:' + (96 + k * 290) + 'px;top:740px;width:270px;height:200px"><p class="lab" style="left:0;top:0;font-size:22px;color:var(--second)">' + (k < 3 ? 'block 1' : 'block 2') + ' · ' + ['time', 'space', 'small net'][k % 3] + '</p><div style="position:absolute;left:0;top:40px;height:34px;width:' + (v * 30) + 'px;border-radius:3px;transform-origin:0 50%;background:var(--accent)"></div><p class="lab num" style="left:0;top:84px;color:var(--second);font-weight:700">' + v.toFixed(1) + '</p></div>'));
    L.append(...this.bars);
    this.bl = kit.h('<p class="lab" style="left:96px;top:700px;color:var(--second)"><b>Size of each change</b> (the token itself has size about 23)</p>');
    L.append(this.bl);
    this.cap = kit.h('<p class="cap">The token keeps its 96 numbers. Each step <b>adds</b> a correction; time attention changes it most.</p>');
    g.append(this.cap);
    this.head = W.head(kit, 'Follow one token', 'One token, step by step', 'ROI 7’s patch in frame t−1: its 96 numbers as a colour strip (red +, blue −), after each step of the encoder.');
    g.append(this.head);
  },
  render(t, kit) {
    W.headIn(kit, this.head, t, -0.3);
    W.push(kit, this.layer, t, 16, 1, 1.008);
    // which stage the main strip shows, blended during each add
    let cur = TK[0].slice();
    for (let k = 0; k < 6; k++) { const a = TK_S0 + k * TK_DT + 0.8, p = eio(seg(t, a, a + 0.7)); if (p > 0) cur = cur.map((v, i) => lerp(v, TK[k + 1][i], p)); }
    const show = eo(seg(t, 0.4, 1.2));
    this.main.forEach((r, i) => { r.style.fill = tkCol(cur[i], 5); r.style.opacity = Math.min(1, show * 1.2 - (i / 96) * 0.2 + 0.2).toFixed(3); });
    let st = 0; for (let k = 0; k < 6; k++) if (t >= TK_S0 + k * TK_DT + 1.15) st = k + 1;
    this.ml.forEach((e, i) => { e.style.opacity = i === st ? eo(seg(t, i ? TK_S0 + (i - 1) * TK_DT + 1.15 : 0.4, (i ? TK_S0 + (i - 1) * TK_DT + 1.15 : 0.4) + 0.3)) : 0; });
    // the change strip appears, then slides up into the token
    let dk = -1; for (let k = 0; k < 6; k++) if (t >= TK_S0 + k * TK_DT) dk = k;
    if (dk >= 0) {
      const a = TK_S0 + dk * TK_DT, inn = eo(seg(t, a, a + 0.4)), up = eio(seg(t, a + 0.8, a + 1.5));
      this.delta.forEach((r, i) => { r.style.fill = tkCol(this.d[dk][i], 5 / 3); });
      this.dg.style.transform = 'translateY(' + (-180 * up).toFixed(1) + 'px)';
      this.dg.style.opacity = (inn * (1 - up)).toFixed(3);
    } else this.dg.style.opacity = 0;
    this.dl.forEach((e, i) => { const a = TK_S0 + i * TK_DT; e.style.opacity = (i === dk ? eo(seg(t, a, a + 0.3)) * (1 - ei(seg(t, a + 1.2, a + 1.5))) : 0).toFixed(3); });
    W.fade(kit, this.dnote, t, TK_S0, TK_S0 + 0.4);
    W.fade(kit, this.bl, t, TK_S0 + 0.6, TK_S0 + 1.0);
    this.bars.forEach((b, k) => { const a = TK_S0 + k * TK_DT + 0.8; b.style.opacity = eo(seg(t, a, a + 0.3)).toFixed(3); b.children[1].style.transform = 'scaleX(' + eio(seg(t, a, a + 0.7)).toFixed(3) + ')'; });
    W.slide(kit, this.cap, t, 14.0, 14.6, 0, 16);
  },
});