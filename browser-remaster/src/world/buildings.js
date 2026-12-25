// Procedural architecture: facades with real openings, reveals, frames, shutters, balconies, shops and roofs.
import { rng } from './rng.js';
import { lots, blocks, VILLA } from './layout.js';
import { tint, WHITE } from './geo.js';
import { roofLife } from './roofs.js';
import { villaRoom } from './interiors.js';
import { tower, needle, officeSide, midSide, windTower, led, halo, rect, PODIUM } from './gulf.js';
const PI = Math.PI, H = { S: 0, E: PI / 2, N: PI, W: -PI / 2 };
const IRON = tint('#24272a'), STONE = tint('#d9ccb0'), TIMBER = tint('#b08a62'), CONC = tint('#e2ddd2');

/** arched or flat opening cut in a wall strip; returns nothing, draws reveal + window or door */
function opening(G, o, y, z, s) {
  const { c, w, h, rise = 0 } = o, x0 = c - w / 2, x1 = c + w / 2, a = y + o.y, b = a + h, d = o.d ?? 0.2, rev = tint(s.trim, 0.72), tr = tint(s.trim);
  // reveals face inwards
  const P = (p, n, u, v, k) => G.poly(p, n, u, v, s.trimL || 'plaster', rev, k);
  P([[x0, a, z], [x0, a, z - d], [x0, b - rise, z - d], [x0, b - rise, z]], [1, 0, 0], [0, 0, 1], [0, 1, 0]); P([[x1, a, z - d], [x1, a, z], [x1, b - rise, z], [x1, b - rise, z - d]], [-1, 0, 0], [0, 0, 1], [0, 1, 0]); P([[x0, a, z], [x1, a, z], [x1, a, z - d], [x0, a, z - d]], [0, 1, 0], [1, 0, 0], [0, 0, 1]);
  if (rise) { let px = x1, py = b - rise; for (let k = 1; k <= 8; k++) { const t = 1 - k / 4, xx = c + t * w / 2, yy = b - rise + rise * Math.sqrt(Math.max(0, 1 - t * t)); P([[xx, yy, z], [px, py, z], [px, py, z - d], [xx, yy, z - d]].reverse(), [-t, -0.6, 0], [1, 0, 0], [0, 0, 1], [.6, .6, .6, .6]); px = xx; py = yy; } }
  else P([[x0, b, z - d], [x1, b, z - d], [x1, b, z], [x0, b, z]], [0, -1, 0], [1, 0, 0], [0, 0, 1], [.55, .55, .55, .55]);
  const zz = z - d + 0.01, fr = tint(o.frame || s.frame), t = o.ft || 0.07, sd = (o.seed || 0) & 255;
  if (o.type === 'open') { const f = tint(o.frame || '#3b2a1c'); for (const x of [x0 - .09, x1 - .01]) G.box(x, x + .1, a, b + .09, z - .03, z + .07, 'timber', f, 'fb'); G.box(x0 - .09, x1 + .09, b, b + .1, z - .03, z + .08, 'timber', f, 'f'); return; }
  if (o.type === 'roll') { G.wall(x0, x1, a, b, zz + 0.04, 'shutter', tint(o.tint || '#9fa7a6')); return; }
  if (o.type === 'door') {
    G.wall(x0, x1, a, b - rise * 0.98, zz, 'planks', tint(o.tint || s.shut)); G.box(c - 0.03, c + 0.03, a, b - rise, zz, zz + 0.05, 'timber', fr, 'fbt'); for (const q of [-1, 1]) for (const [u, v] of [[0.12, 0.42], [0.5, 0.82]]) G.box(c + q * w / 4 - w * .16, c + q * w / 4 + w * .16, a + h * u, a + (h - rise) * v, zz, zz + 0.035, 'timber', tint(o.tint || s.shut, .85), 'f');
    if (rise) G.pane(x0 + .05, x1 - .05, b - rise * 1.02, b - .04, zz + .01, 0, sd, .4, 3, rise * .94); G.detail(1).box(c + .08, c + .13, a + 1, a + 1.18, zz, zz + .1, 'metal', tint('#b08a3c'), 'f'); G.detail(0); return;
  }
  G.pane(x0, x1, a, b, z - d, o.kind || 0, sd, o.lit ?? 0.45, o.depth || 4, rise);
  if (o.kind === 1) { // shopfront: riser, frame, door leaf
    G.box(x0, x1, a, a + .45, zz, zz + .08, o.riser || 'zellige', o.riser ? fr : WHITE, 'fb'); for (const u of [0, .33, .64, 1]) G.box(x0 + (w - t) * u, x0 + (w - t) * u + t, a, b, zz, zz + .1, 'metal', fr, 'fbt'); G.box(x0, x1, b - .55, b - .48, zz, zz + .1, 'metal', fr, 'flr'); G.box(x0, x1, b - t, b, zz, zz + .1, 'metal', fr, 'flr');
    G.wall(x0 + w * .345, x0 + w * .64, a, a + .45, zz + .09, 'metal', fr); return;
  }
  const L = 'timber'; G.box(x0, x0 + t, a, b - rise, zz, zz + .06, L, fr, 'flbt'); G.box(x1 - t, x1, a, b - rise, zz, zz + .06, L, fr, 'frbt'); G.box(x0, x1, a, a + t, zz, zz + .06, L, fr, 'flrb'); if (!rise) G.box(x0, x1, b - t, b, zz, zz + .06, L, fr, 'flrt');
  if (o.bars !== 0) { G.box(c - t / 2, c + t / 2, a, b - rise * .02, zz, zz + .05, L, fr, 'fbt'); const hb = rise ? b - rise : a + h * .68; G.box(x0, x1, hb - t / 2, hb + t / 2, zz, zz + .05, L, fr, 'flr'); if (o.bars === 2) G.box(x0, x1, a + h * .34 - .02, a + h * .34 + .02, zz, zz + .05, L, fr, 'flr'); }
  if (o.sill !== 0) G.box(x0 - .1, x1 + .1, a - .1, a, z - .02, z + .12, s.trimL || 'plaster', tr, 'f');
  if (o.head) { if (rise) { let px = x1 + .12, py = b - rise; for (let k = 1; k <= 8; k++) { const q = 1 - k / 4, xx = c + q * (w / 2 + .12), yy = b - rise + (rise + .12) * Math.sqrt(Math.max(0, 1 - q * q)); G.beam([px, py, z + .02], [xx, yy, z + .02], .1, s.trimL || 'plaster', tr, .16); px = xx; py = yy; } } else G.box(x0 - .12, x1 + .12, b, b + .16, z - .02, z + .09, s.trimL || 'plaster', tr, 'f'); }
  if (o.shut) { const sw = w / 2, top = b - rise * .55, sc = tint(s.shut); for (const q of [-1, 1]) { if (o.shut === 2 && q > 0) { G.wall(c, x1, a, top, z - .05, 'shutter', sc); continue; } const u0 = q < 0 ? x0 - sw - .02 : x1 + .02; G.box(u0, u0 + sw, a - .02, top, z, z + .045, 'shutter', sc, 'f'); G.box(u0, u0 + .06, a - .02, top, z, z + .065, 'timber', tint(s.shut, .9), 'f'); G.box(u0 + sw - .06, u0 + sw, a - .02, top, z, z + .065, 'timber', tint(s.shut, .9), 'f'); } }
}
/** one storey of wall with its openings */
function strip(G, W, y, h, ops, z, layer, c, s, kb = 1, kt = 1) {
  let x = -W / 2; ops.sort((p, q) => p.c - q.c);
  for (const o of ops) {
    const x0 = o.c - o.w / 2, x1 = o.c + o.w / 2, a = y + o.y, b = a + o.h, r = o.rise || 0;
    G.wall(x, x0, y, y + h, z, layer, c, kb, kt); G.wall(x0, x1, y, a, z, layer, c, kb, 1);
    if (r) { let px = x0, py = b - r; for (let k = 1; k <= 8; k++) { const t = k / 4 - 1, xx = o.c + t * o.w / 2, yy = b - r + r * Math.sqrt(Math.max(0, 1 - t * t)); G.poly([[px, py, z], [xx, yy, z], [xx, y + h, z], [px, y + h, z]], [0, 0, 1], [1, 0, 0], [0, 1, 0], layer, c); px = xx; py = yy; } }
    else G.wall(x0, x1, b, y + h, z, layer, c, 1, kt);
    opening(G, o, y, z, s); x = x1;
  }
  G.wall(x, W / 2, y, y + h, z, layer, c, kb, kt);
}
/** profile [[z,y],...] swept along the facade, mitred at open corners */
function moulding(G, W, y, z, prof, layer, c, ml = 1, mr = 1) {
  for (let i = 0; i + 1 < prof.length; i++) { const [a, b] = prof[i], [d, e] = prof[i + 1], l = Math.hypot(d - a, e - b), n = [0, -(d - a) / l, (e - b) / l]; const k = n[1] < -.3 ? .62 : 1; G.poly([[-W / 2 - a * ml, y + b, z + a], [W / 2 + a * mr, y + b, z + a], [W / 2 + d * mr, y + e, z + d], [-W / 2 - d * ml, y + e, z + d]], n, [1, 0, 0], [0, Math.abs(n[2]), Math.abs(n[1])], layer, c, [k, k, k, k]); }
}
export const CORNICE = [[0, 0], [.08, 0], [.08, .12], [.22, .2], [.34, .34], [.42, .36], [.42, .5], [0, .54]], BAND = [[0, 0], [.1, .02], [.1, .18], [0, .22]];
export function railing(G, x0, x1, y, z0, z1, kind, c) { // three-sided balcony rail; z0 wall, z1 front
  const seg = (a, b) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]), P = (t, yy) => [a[0] + (b[0] - a[0]) * t, y + yy, a[1] + (b[1] - a[1]) * t];
    if (kind === 'glass') { const n = [(b[1] - a[1]) / l * -1, 0, (b[0] - a[0]) / l]; G.beam(P(0, 1.04), P(1, 1.04), .05, 'metal', c); const m = Math.max(1, Math.round(l / 1.3)); for (let i = 0; i <= m; i++) G.beam(P(i / m, 0), P(i / m, 1.04), .04, 'metal', c); G.poly([P(0, .08), P(1, .08), P(1, .95), P(0, .95)], n[2] > 0 || b[1] !== a[1] ? [Math.abs(n[0]) * (a[0] > 0 ? 1 : -1), 0, n[2]] : n, [1, 0, 0], [0, 1, 0], 'plain', tint('#5f7f84')); return; }
    if (kind === 'wood') { const n = Math.abs(b[1] - a[1]) > .01; G.beam(P(0, 1), P(1, 1), .09, 'timber', c); G.beam(P(0, .06), P(1, .06), .08, 'timber', c); const m = Math.max(1, Math.round(l / .5)); for (let i = 0; i < m; i++) { G.beam(P(i / m, .06), P((i + 1) / m, 1), .045, 'timber', c); G.beam(P((i + 1) / m, .06), P(i / m, 1), .045, 'timber', c); } return; }
    if (kind === 'solid') { const n = Math.abs(b[1] - a[1]) > .01; if (n) G.box(a[0] - .05, a[0] + .05, y, y + 1, Math.min(a[1], b[1]), Math.max(a[1], b[1]), 'plaster', c, 'nfb'); else G.box(a[0], b[0], y, y + 1, a[1] - .1, a[1], 'plaster', c, 'b'); return; }
    if (kind === 'stone') { G.beam(P(0, .95), P(1, .95), .2, 'plaster', c, .1); G.beam(P(0, .08), P(1, .08), .2, 'plaster', c, .16); const m = Math.max(1, Math.round(l / .26)); for (let i = 0; i <= m; i++) { const p = P(i / m, 0); if (i % 8 === 0 || i === m) G.box(p[0] - .11, p[0] + .11, y, y + .95, p[2] - .11, p[2] + .11, 'plaster', c, 'bt'); else G.lathe(p[0], p[2], [[.05, y + .14], [.085, y + .34], [.04, y + .6], [.06, y + .9]], 6, 'plaster', c); } return; }
    G.beam(P(0, 1), P(1, 1), .05, 'metal', c); G.beam(P(0, .1), P(1, .1), .035, 'metal', c); G.detail(1); G.beam(P(0, .82), P(1, .82), .025, 'metal', c); const m = Math.max(1, Math.round(l / .15)); for (let i = 0; i <= m; i++) { const p = P(i / m, 0); G.box(p[0] - .01, p[0] + .01, y + .1, y + 1, p[2] - .01, p[2] + .01, 'metal', c, 'bt'); } G.detail(0); };
  seg([x0, z1], [x1, z1]); if (z0 !== null) { seg([x0, z0], [x0, z1]); seg([x1, z0], [x1, z1]); }
}
function balcony(G, c, w, y, z, d, kind, col, slab) { G.box(c - w / 2, c + w / 2, y - .16, y, z, z + d, 'concrete', slab, 'f'); if (d < 1.1) for (const q of [-1, 1]) G.beam([c + q * w * .38, y - .5, z + .02], [c + q * w * .38, y - .12, z + d * .8], .1, 'concrete', slab, .14); railing(G, c - w / 2 + .04, c + w / 2 - .04, y, z, z + d - .05, kind, col); }
function awning(G, c, w, y, z, d, a, b, drop = .7) {
  const n = Math.max(3, Math.round(w / .38)), l = Math.hypot(d, drop), N = [0, d / l, drop / l]; for (let i = 0; i < n; i++) { const x0 = c - w / 2 + w * i / n, x1 = x0 + w / n, k = tint(i % 2 ? a : b); G.poly([[x0, y - drop, z + d], [x1, y - drop, z + d], [x1, y, z], [x0, y, z]], N, [1, 0, 0], [0, 0, 1], 'fabric', k); G.poly([[x0, y - drop - .24, z + d], [x1, y - drop - .24, z + d], [x1, y - drop, z + d], [x0, y - drop, z + d]], [0, 0, 1], [1, 0, 0], [0, 1, 0], 'fabric', k); }
  G.poly([[c - w / 2, y - .02, z], [c + w / 2, y - .02, z], [c + w / 2, y - drop - .02, z + d], [c - w / 2, y - drop - .02, z + d]], [0, -N[1], -N[2]], [1, 0, 0], [0, 0, 1], 'fabric', tint(a, .45)); for (const q of [-1, 1]) G.beam([c + q * w / 2, y - drop, z], [c + q * w / 2, y - drop - .02, z + d], .03, 'metal', IRON);
}
function signBoard(G, i, c, y, w, z, lit = 1) { const h = w / 4; G.box(c - w / 2 - .04, c + w / 2 + .04, y - h / 2 - .04, y + h / 2 + .04, z, z + .1, 'metal', IRON, 'f'); G.poster('sign', 'sign' + i, c, y, w, h, z + .105, 0, WHITE, 255, lit); if (lit) { G.detail(1); for (const q of [-.3, .3]) { G.beam([c + q * w, y + h / 2, z + .05], [c + q * w, y + h / 2 + .2, z + .45], .025, 'metal', IRON); G.bulb(c + q * w, y + h / 2 + .17, z + .47, .05, tint('#ffd9a0')); } G.detail(0); } }
function acUnit(G, x, y, z) { G.detail(1); G.box(x - .4, x + .4, y, y + .55, z, z + .32, 'metal', tint('#d9d8d2'), 'f'); G.poster('decal', 'manhole', x - .1, y + .28, .46, .46, z + .325); G.box(x - .3, x - .26, y - .15, y, z, z + .3, 'metal', IRON, 'f'); G.box(x + .26, x + .3, y - .15, y, z, z + .3, 'metal', IRON, 'f'); G.detail(0); }

const PAL = {
  old: { walls: ['#e2c594', '#dbbd8e', '#e6cda2', '#d8bc92', '#dcc39c', '#e8d3ac'], shut: ['#6b4a2e', '#7a5638', '#5b4433', '#2f6f78', '#6d4a33'], frame: '#5a4029', trim: '#d8c8a4', trimL: 'ashlar' },
  market: { walls: ['#efe6d4', '#e6d6b8', '#f3efe6', '#e0cba6', '#ece0cc', '#dcd8cc'], shut: ['#2f6f7e', '#5b6f62', '#a3794f', '#4a6d8c', '#7b7a55'], frame: '#efe8da', trim: '#efe8d8' },
  modern: { walls: ['#f4f1ea', '#e9e2d4', '#e4e7e6', '#efe4d0', '#d8cdb9'], shut: ['#8c8f8c', '#a3794f'], frame: '#3b4044', trim: '#dcd8cf' },
  office: { walls: ['#cfd3d3', '#b9ada0', '#8f9a9f'], shut: ['#777'], frame: '#30363a', trim: '#c9ccca' },
  corniche: { walls: ['#f5efe0', '#f1e3c6', '#ece9e0', '#f3dcc4'], shut: ['#2f6f86', '#4c7a68', '#e9e4d8', '#38617c'], frame: '#f4efe4', trim: '#fbf6ea' },
};
const FH = { old: [3.7, 3.2], market: [3.9, 3.15], modern: [3.9, 3.1], office: [4.8, 3.4], corniche: [4.6, 3.5], garage: [5, 3] };
export const heightOf = (l) => l.type === 'office' ? PODIUM + .5 : FH[l.type][0] + (l.floors - 1) * FH[l.type][1];
const inside = (x, z, e = 0) => lots.find((l) => x > l.x0 - e && x < l.x1 + e && z > l.z0 - e && z < l.z1 + e);
const DIR = { N: [0, -1], S: [0, 1], E: [1, 0], W: [-1, 0] };
function sideInfo(l, sd) {
  const [dx, dz] = DIR[sd], mx = (l.x0 + l.x1) / 2, mz = (l.z0 + l.z1) / 2, W = dx ? l.z1 - l.z0 : l.x1 - l.x0, ex = dx ? (dx > 0 ? l.x1 : l.x0) : mx, ez = dz ? (dz > 0 ? l.z1 : l.z0) : mz;
  let touch = 0, low = 99, pts = [-.45, -.2, .1, .3, .45]; for (const t of pts) { const n = inside(ex + dx * .3 + (dz ? t * W : 0), ez + dz * .3 + (dx ? t * W : 0)); if (n) { touch++; low = Math.min(low, heightOf(n)); } }
  const r = { sd, W, x: ex, z: ez, h: H[sd] }; if (touch === pts.length) return { ...r, kind: 'party', low }; if (sd === l.front) return { ...r, kind: 'front' }; if (touch) return { ...r, kind: 'back' };
  const b = blocks.find((q) => mx > q.x0 && mx < q.x1 && mz > q.z0 && mz < q.z1);
  if (!b) return { ...r, kind: (sd === 'S' && l.z1 > 130) || (sd === 'E' && l.x1 > 83 && l.x1 < 84) ? 'street' : 'back' };
  if (b.name === 'J' && l.x0 < 84) return { ...r, kind: 'street' };
  for (let k = 1; k < 80; k++) { const x = ex + dx * k, z = ez + dz * k; if (x < b.x0 || x > b.x1 || z < b.z0 || z > b.z1) break; if (inside(x, z)) return { ...r, kind: k < 9 && b.alley && Math.abs(ez + dz * 2 + 101) < 5 ? 'street' : 'back' }; }
  return { ...r, kind: 'street' };
}

const SIGN_OF = { bakery: 0, cafe: 2, supplies: 14, market: 8, hotel: 19, souk: 26, garage: 1 };
let shopN = 2;
function drawLot(G, l) {
  if (l.type === 'needle') { needle(G, (l.x0 + l.x1) / 2, (l.z0 + l.z1) / 2); return; }
  const r = rng(l.seed), T = l.type, p = PAL[T] || PAL.market, [g0, fh] = FH[T], top = heightOf(l), wallC = r.pick(p.walls), s = { trim: p.trim, trimL: p.trimL, frame: p.frame, shut: r.pick(p.shut) }, mx = (l.x0 + l.x1) / 2, mz = (l.z0 + l.z1) / 2;
  G.at(mx, mz); const sides = ['N', 'S', 'E', 'W'].map((d) => sideInfo(l, d)), open = (d) => { const q = sides.find((k) => k.sd === d); return q.kind !== 'party'; }, wL = T === 'old' ? (l.id % 7 === 0 ? 'plaster_old' : 'plaster') : 'plaster', wc = tint(wallC), tr = tint(p.trim);
  const Lr = { N: ['E', 'W'], S: ['W', 'E'], E: ['S', 'N'], W: ['N', 'S'] }, par = T === 'office' ? 1.2 : T === 'old' ? .8 : 1; const tile = false, mid = T === 'market' || T === 'modern' || T === 'corniche', ptop = tile ? top : top + par;
  const accent = r.pick([['#b5402f', '#f3ead8'], ['#2f6f86', '#f3ead8'], ['#3e7a56', '#f1e6cf'], ['#d59a35', '#f6eedb'], ['#7a2d3e', '#efe0c8']]);
  const bal = r.chance(.5) ? 'iron' : r.pick(['iron', 'solid']), balM = r.pick(['glass', 'solid', 'iron']), bays0 = T === 'old' ? 2.7 : T === 'market' ? 2.9 : T === 'modern' ? 3.7 : 3.3;
  for (const q of sides) {
    G.frame(q.x, .15, q.z, q.h); const W = q.W, ml = open(Lr[q.sd][0]) ? 1 : 0, mr = open(Lr[q.sd][1]) ? 1 : 0;
    if (q.kind === 'party') { if (q.low < ptop) G.wall(-W / 2, W / 2, q.low - .3, ptop, 0, 'plaster', tint(wallC, .9)); continue; }
    if (T === 'garage') { garage(G, l, q, r); continue; }
    if (T === 'office') { officeSide(G, l, q, q.kind === 'front', wc); continue; }
    if (mid && q.kind === 'back') { G.wall(-W / 2, W / 2, 0, g0, 0, 'plain', tint(wallC, .85)); midSide(G, l, q, W, g0, top, fh, r, wallC, 0); G.wall(-W / 2, W / 2, top, ptop, 0, 'plain', wc); continue; }
    if (q.kind === 'back') { const n = Math.max(1, Math.round(W / 4)); for (let f = 0; f < l.floors; f++) { const y = f ? g0 + (f - 1) * fh : 0, ops = []; for (let i = 0; i < n; i++) if (f && r.chance(.7)) ops.push({ c: (i + .5 - n / 2) * W / n, w: 1, h: 1.3, y: .95, seed: r() * 255, sill: 0 }); strip(G, W, y, f ? fh : g0, ops, 0, 'plaster', tint(wallC, .88), s); } G.wall(-W / 2, W / 2, top, ptop, 0, 'plaster', tint(wallC, .9)); continue; }
    const front = q.kind === 'front', n = Math.max(1, Math.round(W / bays0)), bw = W / n;
    // contact shade on the pavement
    G.card('decal', 'shade', [[W / 2, .006, 0], [-W / 2, .006, 0], [-W / 2, .006, 1.1], [W / 2, .006, 1.1]].reverse(), [0, 1, 0], WHITE, 215);
    if (T === 'office') { office(G, l, q, W, r, front, g0, fh, top, tint(wallC), s); continue; }
    // ---- ground floor ----
    const ops = [], bakery = l.name === 'bakery', gn = T === 'modern' ? Math.max(2, Math.round(W / 4.2)) : T === 'corniche' ? n : Math.max(2, Math.round(W / 3.9)), gb = W / gn, base = T === 'old' ? 'plaster' : T === 'corniche' ? 'travertine' : r.pick(['ashlar', 'travertine', 'travertine', 'plaster']), bc = T === 'old' ? tint(wallC, .96) : T === 'corniche' ? tint('#fbf3e2') : base === 'plaster' ? tint(wallC, .8) : tint('#e8e0d0');
    const shops = []; const doorAt = r.int(0, gn - 1);
    if (front && l.room) { const m = l.room, a = m.dw / 2 + .45, e = W / 2 - .4, w = e - a; ops.push({ c: 0, w: m.dw, h: m.dh, y: 0, type: 'open', d: m.t }); for (const q of [-1, 1]) ops.push({ c: q * (a + e) / 2, w, h: 2.75, y: 0, d: .2, kind: 1, seed: l.id * 7 + q * 40 + 90, lit: 1, depth: 5, frame: { bakery: '#4a2c1c', cafe: '#1d4a57', supplies: '#2b3033', souk: '#5a3f2a' }[l.enter] || '#2b3033' }); shops.push({ c: 0, w: 4, y: 2.75 }); }
    else for (let i = 0; i < gn; i++) { const c = (i + .5 - gn / 2) * gb, sd = r() * 255;
      if (!front) { if (r.chance(.35)) ops.push({ c, w: 1.05, h: 1.25, y: 1.3, rise: T === 'old' ? .3 : 0, seed: sd, shut: r.chance(.4) ? 1 : 0, bars: 2 }); else if (r.chance(.2)) ops.push({ c, w: 1.15, h: 2.3, y: 0, type: 'door', d: .25, rise: T === 'old' ? .35 : 0 }); continue; }
      if (bakery ? i === gn - 1 : i === doorAt) ops.push({ c, w: Math.min(1.5, gb - .8), h: T === 'corniche' ? 3 : 2.6, y: .0, rise: T === 'old' || T === 'corniche' ? .6 : 0, type: 'door', d: .3, seed: sd });
      else if (T === 'old' && !bakery && !r.chance(.45)) { ops.push({ c, w: 1.15, h: 1.7, y: .95, rise: .4, seed: sd, shut: r.chance(.6) ? 1 : 0, head: 1, bars: 2 }); }
      else { const w = gb - .75, sh = (T === 'old' ? 2.75 : 2.9), closed = !bakery && r.chance(.22); ops.push({ c, w, h: sh, y: 0, d: .32, kind: 1, type: closed ? 'roll' : 0, tint: r.pick(['#8fa3a6', '#7f8f7c', '#b3a58c', '#6f8fa3']), seed: sd, lit: closed ? 0 : .92, depth: 5, frame: bakery ? '#4a2c1c' : r.pick(['#2b3033', '#3d5a4a', '#6b2f2a', '#e7e0d0', '#27475a']), rise: 0 }); shops.push({ c, w, closed, y: sh }); }
    }
    strip(G, W, 0, g0, ops, 0, base, bc, s, .66, 1);
    if (T === 'old' || T === 'corniche') { const d = l.room && front ? l.room.dw / 2 + .1 : 0; if (d) { G.box(-W / 2 - .06 * ml, -d, 0, .35, 0, .07, 'ashlar', tint('#bfae8c'), 'fb'); G.box(d, W / 2 + .06 * mr, 0, .35, 0, .07, 'ashlar', tint('#bfae8c'), 'fb'); } else G.box(-W / 2 - .06 * ml, W / 2 + .06 * mr, 0, .35, 0, .07, 'ashlar', tint('#bfae8c'), 'fb'); }
    for (const o of ops) if (o.type === 'door' && !l.room) { G.box(o.c - o.w / 2 - .25, o.c + o.w / 2 + .25, 0, .13, 0, .42, 'ashlar', STONE, 'fb'); if (r.chance(.6)) { G.detail(1); G.beam([o.c, o.h + .45, 0], [o.c, o.h + .5, .3], .03, 'metal', IRON); G.lampBox(o.c - .09, o.c + .09, o.h + .16, o.h + .45, .2, .38, tint('#ffd59a')); G.detail(0); } }
    let si = -1; for (const k of shops) {
      const w = Math.min(k.w, 3.6), yy = Math.min(g0 - .48, k.y + .62); if (l.room) { signBoard(G, SIGN_OF[l.enter], 0, Math.min(g0 - .5, l.room.dh + .72), 4.4, .06); for (const q of ops) if (q.type !== 'open' && l.enter !== 'souk' && l.enter !== 'market') awning(G, q.c, q.w + .3, k.y + .12, .02, 1.35, { bakery: '#a63d2b', cafe: '#1d4a57', supplies: '#3d4a42', hotel: '#8b5a1e' }[l.enter], '#f4e7cb', .55); continue; } if (bakery) { if (si < 0) { signBoard(G, 0, k.c + (shops.length > 1 ? gb / 2 : 0), yy + .02, 4, .06); si = 0; } awning(G, k.c, k.w + .3, k.y + .12, .02, 1.45, '#a63d2b', '#f4e7cb', .6); G.detail(1).poster('decal', 'menu', k.c + k.w / 2 + .32, 1.6, .5, .75, .02); G.detail(0); continue; }
      si = shopN; do shopN++; while ([2, 8, 14, 26].includes(shopN)); if (shopN === 18) shopN = 22; if (shopN === 24) shopN = 27; if (shopN > 27) shopN = 3; if (T === 'corniche') si = [6, 23, 16, 22, 11][shopN % 5];
      signBoard(G, si, k.c, yy, w, .04, k.closed ? 0 : 1); if (!k.closed && r.chance(.72)) awning(G, k.c, k.w + .2, k.y + .1, .02, r.range(1.0, 1.4), ...accent);
      if (k.closed && r.chance(.7)) { const near = l.x0 > 10 && l.z0 < 0; G.poster('decal', near || r.chance(.4) ? r.pick(['tagA', 'tagB', 'tagC']) : r.pick(['poster3', 'poster0', 'tagC']), k.c, 1.4, 1.7, 1.3, -.2); }
    }
    // storytelling on blank ground walls
    if (r.chance(front ? .28 : .85)) { const near = Math.max(0, 1 - Math.hypot(mx - 110, mz + 90) / 190), c = r.range(-.35, .35) * W; if (!ops.some((o) => Math.abs(o.c - c) < o.w / 2 + 1)) { if (r() < .25 + near) { const k = r.pick(['tagA', 'tagA', 'tagB', 'tagC', 'tagD']), a = { tagA: [2.7, 2], tagB: [2.4, 1.2], tagC: [1.4, 1.4], tagD: [1.2, 1.2] }[k]; G.poster('decal', k, c, 1.45, ...a, .012, r.range(-.05, .05)); } else for (let i = 0; i < 3; i++) G.poster('decal', 'poster' + r.int(0, 3), c + i * .62 - .6, 1.55 + r.range(-.06, .06), .56, .75, .012, r.range(-.05, .05)); } }
    if (mid) { midSide(G, l, q, W, g0, top, fh, r, wallC, 1); G.box(-W / 2 - .1 * ml, W / 2 + .1 * mr, top - .1, ptop, -.25, .14, 'plain', wc, 'b'); G.box(-W / 2, W / 2, g0 - .12, g0 + .2, -.05, .2, 'plain', tr, 'f'); if (l.floors > 7) led(G, [-W / 2, ptop + .06, .1], [W / 2, ptop + .06, .1], .12, ['#ffd9a0', '#7fd8ff', '#ffffff'][l.id % 3]); if (T === 'corniche' && front && W > 14 && l.floors > 11) { signBoard(G, l.enter === 'hotel' ? 19 : 18, 0, ptop + 1.5, 10, -.6, 1); for (const x of [-3, 3]) G.beam([x, ptop, -.7], [x, ptop + .4, -.7], .12, 'metal', IRON); } continue; }
    // ---- upper floors ----
    moulding(G, W, g0 - .11, 0, BAND, p.trimL || 'plaster', tr, ml, mr);
    const oriel = T === 'old' && front && r.chance(.75) ? r.pick(n > 2 ? [1, n - 2] : [0]) : -1, pat = Array.from({ length: n }, () => r.chance(T === 'corniche' ? .55 : .4)), stripe = r.chance(.5) ? r.int(0, n - 1) : -1;
    for (let f = 1; f < l.floors; f++) {
      const y = g0 + (f - 1) * fh, up = []; const contB = T === 'modern' && front;
      for (let i = 0; i < n; i++) { const c = (i + .5 - n / 2) * bw, sd = r() * 255; if (i === oriel) continue; if (!front && r.chance(.3)) continue;
        const bA = T !== 'modern' && pat[i] && (front || r.chance(.4)), shut = r.chance(T === 'old' ? .55 : T === 'corniche' ? .8 : .7) ? (r.chance(.15) ? 2 : 1) : 0;
        if (T === 'modern') { const w = front ? bw * .66 : 1.5; up.push({ c, w, h: front ? 2.35 : 1.35, y: front ? .04 : .95, seed: sd, sill: front ? 0 : 1, bars: 1, d: .25, depth: 5 }); continue; }
        const w = T === 'corniche' ? 1.25 : 1.12; up.push({ c, w, h: bA ? 2.35 : T === 'corniche' ? 2.1 : 1.6, y: bA ? .04 : T === 'corniche' ? .4 : .82, rise: T === 'old' ? .42 : T === 'corniche' && f === 1 ? .5 : 0, seed: sd, shut: bw > w * 2.02 ? shut : 0, sill: bA ? 0 : 1, head: T !== 'old' || r.chance(.6), bars: 2 });
        if (bA) balcony(G, c, Math.min(bw - .25, 2.5), y + .02, 0, .95, T === 'corniche' ? 'stone' : 'wood', tint('#8a6440'), tint('#8a6440'));
        else if (r.chance(.16)) acUnit(G, c + w * .2, y + .12, .01);
      }
      strip(G, W, y, fh, up, 0, wL, wc, s, 1, f === l.floors - 1 ? .86 : 1);
      if (contB) { const a = -W / 2 + .25, b = W / 2 - .25, d = 1.35; G.box(a, b, y - .2, y, 0, d, 'concrete', CONC, 'f'); railing(G, a + .04, b - .04, y, 0, d - .06, balM, balM === 'solid' ? (f % 2 ? tint(s.shut, 1.1) : wc) : balM === 'glass' ? tint('#b8bdbd') : IRON); for (let i = 1; i < n; i++) if (i % 2 === 0) G.box(-W / 2 + i * bw - .07, -W / 2 + i * bw + .07, y, y + fh - .2, 0, d - .1, 'plaster', wc, 'fbt'); for (let i = 0; i < n; i++) if (r.chance(.3)) { G.detail(1).box(-W / 2 + (i + .1) * bw, -W / 2 + (i + .1) * bw + .8, y + .02, y + .6, .06, .4, 'metal', tint('#dedcd5'), 'fb'); G.detail(0); } else if (r.chance(.25)) { G.detail(1); for (let k = 0; k < 4; k++) G.wall(-W / 2 + (i + .2 + k * .16) * bw, -W / 2 + (i + .32 + k * .16) * bw, y + .35 - r() * .2, y + 1.02, d + .02, 'fabric', tint(r.pick(['#d8d4c8', '#a5443a', '#3b5f78', '#c99d4b', '#6d7f5c']))); G.detail(0); } }
      else if (T !== 'old' && f < l.floors - 1 && T === 'corniche') moulding(G, W, y + fh - .1, 0, BAND, 'plaster', tr, ml, mr);
    }
    if (oriel >= 0) { // projecting timber bay on brackets, the street's signature
      const c = (oriel + .5 - n / 2) * bw, w = 2.5, d = 1.0, y = g0 + .12, y1 = Math.min(top - .35, y + (l.floors - 1) * fh - .5), wd = tint(r.pick(['#8a6340', '#6f5138', '#7d8a86', '#5f7f88'])), dk = tint('#6d4c32'), nf = l.floors - 1;
      strip(G, W, g0, 0.001, [], 0, wL, wc, s); G.wall(c - bw / 2, c + bw / 2, 0, 0, 0, wL, wc);
      G.box(c - w / 2, c + w / 2, y - .14, y, 0, d + .06, 'timber', dk, 'f'); for (const x of [-w / 2 + .15, 0, w / 2 - .15]) { G.beam([c + x, y - 1.0, .02], [c + x, y - .1, d - .1], .14, 'timber', dk, .16); G.beam([c + x, y - 1.05, .05], [c + x, y - .1, .05], .12, 'timber', dk); }
      const wins = (W2, k) => { for (let f = 0; f < nf; f++) { const yy = y + f * fh, hh = f === nf - 1 ? y1 - yy : fh, m = k ? 1 : 3, o = []; for (let i = 0; i < m; i++) o.push({ c: (i + .5 - m / 2) * W2 / m, w: k ? .5 : .62, h: 1.35, y: .85, rise: .28, seed: r() * 255, sill: 0, bars: 2, d: .08, ft: .05 }); strip(G, W2, yy, hh, o, 0, 'planks', wd, { ...s, trim: '#8a6a4a', trimL: 'timber', frame: '#4a3423' }); G.box(-W2 / 2, W2 / 2, yy + .68, yy + .78, 0, .05, 'timber', dk, 'f'); G.box(-W2 / 2, W2 / 2, yy + 2.32, yy + 2.4, 0, .05, 'timber', dk, 'f'); } };
      const fr = { ...G.F }, to = (x, z, a) => G.frame(fr.x + x * fr.c + z * fr.s, .15, fr.z - x * fr.s + z * fr.c, fr.h + a); to(c, d, 0); wins(w, 0); to(c - w / 2, d / 2, -PI / 2); wins(d, 1); to(c + w / 2, d / 2, PI / 2); wins(d, 1); G.F = fr;
      for (const q2 of [-1, 1]) G.box(c + q2 * w / 2 - .06, c + q2 * w / 2 + .06, y, y1, d - .06, d + .04, 'timber', dk, 'bt'); const e = .28; G.poly([[c - w / 2 - e, y1 - .05, d + e], [c + w / 2 + e, y1 - .05, d + e], [c + w / 2 + e, y1 + .55, 0], [c - w / 2 - e, y1 + .55, 0]], [0, .9, .43], [1, 0, 0], [0, 0, -1], 'roof', WHITE); G.box(c - w / 2 - e, c + w / 2 + e, y1 - .17, y1 - .05, 0, d + e, 'timber', dk, 'ft');
      // the wall behind the bay
      G.wall(c - bw / 2, c + bw / 2, g0, top, -.005, wL, wc);
    }
    if (T === 'old') for (let i = 0, m = Math.round(W / 1.1); i < m; i++) { const x = (i + .5 - m / 2) * W / m; G.box(x - .3, x + .3, ptop, ptop + .5, -.25, 0, 'plaster', wc, 'b'); G.box(x - .15, x + .15, ptop + .5, ptop + .75, -.25, 0, 'plaster', wc, 'b'); } // stepped merlons
    if (T === 'old' && front) { G.box(-W / 2, W / 2, top - .28, top - .06, .0, .12, 'timber', tint('#7a5538'), 'f'); G.detail(1); for (let x = -W / 2 + .3; x < W / 2; x += .8) G.box(x - .07, x + .07, top - .22, top - .06, 0, .42, 'timber', tint('#6b4a30'), 'f'); G.detail(0); }
    moulding(G, W, top - .06, 0, T === 'modern' ? BAND : CORNICE, p.trimL && T !== 'old' ? p.trimL : 'plaster', tr, ml, mr);
    if (!tile) { G.wall(-W / 2, W / 2, top + (T === 'modern' ? .1 : .48), ptop, 0, wL, wc); G.box(-W / 2 - .05 * ml, W / 2 + .05 * mr, ptop, ptop + .09, -.25, .06, 'concrete', tr, ''); }
    // drainpipe, leaks, service cables
    if (r.chance(.75)) { const x = (r.chance(.5) ? 1 : -1) * (W / 2 - .18); G.cyl(x, .09, .2, top - .1, .05, .05, 6, 'metal', tint(r.pick(['#8c8a80', '#5d5a54', '#a99d86'])), false); G.box(x - .13, x + .13, top - .35, top - .1, .01, .2, 'metal', tint('#7c7a70'), 'f'); }
    for (let i = 0; i < 1; i++) if (r.chance(.4)) { const hh = r.range(1.6, 3.4); G.poster('decal', 'leak', r.range(-.45, .45) * W, top - .1 - hh / 2, r.range(.9, 2.2), hh, .008, 0, WHITE, r.range(110, 210)); }
    if (T === 'corniche' && front && l.floors === 5 && W > 14) { signBoard(G, l.x0 < 0 ? 18 : 19, 0, ptop + 1.0, 8, -.6, 1); for (const x of [-3, 3]) G.beam([x, ptop, -.7], [x, ptop + .4, -.7], .12, 'metal', IRON); }
    if (r.chance(.12) && front) { const x = (r.chance(.5) ? 1 : -1) * W * .42; bougainvillea(G, x, 1.2, g0 + r.range(.5, 2.5), r); }
  }
  // ---- roof ----
  G.frame(mx, .15, mz, 0); const hx = (l.x1 - l.x0) / 2, hz = (l.z1 - l.z0) / 2;
  if (tile) { hipRoof(G, 0, 0, hx + .45, hz + .45, top + .4, Math.min(hx, hz) * .42); return; }
  G.poly([[-hx, top + .02, hz], [hx, top + .02, hz], [hx, top + .02, -hz], [-hx, top + .02, -hz]], [0, 1, 0], [1, 0, 0], [0, 0, 1], T === 'garage' ? 'metal' : 'gravel', tint('#cfc6b4'));
  if (T === 'garage') return; const ry = top + .02;
  for (const [a, b, c, d] of [[-hx, hx, -hz, -hz + .2], [-hx, hx, hz - .2, hz], [-hx, -hx + .2, -hz, hz], [hx - .2, hx, -hz, hz]]) G.box(a, b, ry, ptop, c, d, 'plaster', tint(wallC, .9), 'b');
  if (T === 'office') { const H = l.floors * 3.6, w = hx * 2 - 3, d = hz * 2 - 3; tower(G, r, w, d, PODIUM, H, l.id % 6); return; }
  if (T === 'old' && l.id % 5 < 2 + (l.enter ? 9 : 0)) windTower(G, (l.id % 2 ? .45 : -.45) * hx, (l.id % 3 - 1) * .4 * hz, ry, 3.0, 6.6 + l.id % 3, wallC);
  const sx = r.range(-.4, .4) * hx, sz = r.range(-.4, .4) * hz; G.cube(sx, ry, sz, 3, 2.5, 2.6, 'plaster', wc); G.box(sx - 1.6, sx + 1.6, ry + 2.5, ry + 2.62, sz - 1.4, sz + 1.4, 'concrete', CONC, 'b');
  for (let i = r.int(1, 3); i--;) { const x = r.range(-.75, .75) * hx, z = r.range(-.75, .75) * hz, k = tint(r.pick(['#e8e6de', '#3f7f9f', '#2d2f31', '#d8d2c0'])); if (Math.abs(x - sx) < 2.4 && Math.abs(z - sz) < 2.2) continue; for (const [a, b] of [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]]) G.box(x + a - .04, x + a + .04, ry, ry + 1.2, z + b - .04, z + b + .04, 'metal', IRON, 'bt'); G.lathe(x, z, [[.72, ry + 1.2], [.75, ry + 1.6], [.75, ry + 2.4], [.55, ry + 2.7], [.18, ry + 2.78], [.001, ry + 2.8]], 12, 'plain', k); }
  G.detail(1); for (let i = r.int(2, 5); i--;) { const x = r.range(-.85, .85) * hx, z = r.range(-.85, .85) * hz; if (r.chance(.5)) { G.cube(x, ry, z, .95, .85, .5, 'metal', tint('#d5d3cb')); } else { const h = r.range(1.6, 3.4); G.beam([x, ry, z], [x, ry + h, z], .04, 'metal', tint('#8b8d8e')); for (let k = 0; k < 5; k++) G.beam([x - .45 + k * .05, ry + h - k * .16, z], [x + .45 - k * .05, ry + h - k * .16, z], .015, 'metal', tint('#a9abab')); } if (r.chance(.6)) dish(G, x + 1, ry + .8, z, r() * 6); } G.detail(0);
  if (!(T === 'office' && l.floors > 9)) roofLife(G, l, hx, hz, ry, [sx, sz]);
  if (T === 'office' && l.floors > 9) { G.cube(0, ry, 0, hx * 1.1, 3.2, hz * 1.1, 'metal', tint('#aab0b0')); G.beam([0, ry + 3, 0], [0, ry + 12, 0], .18, 'metal', tint('#b04a3a')); G.bulb(0, ry + 12, 0, .2, tint('#ff3018')); }
}
function dish(G, x, y, z, h) { const s = Math.sin(h), c = Math.cos(h), n = 10, C = [x, y, z], pt = (a, R, d) => { const u = Math.cos(a) * R, v = Math.sin(a) * R; return [x + u * c + (v * .55 + d) * s, y + v * .83, z - u * s + (v * -.55 + d) * c]; }; G.beam([x, y - .8, z], [x, y, z], .05, 'metal', IRON); const k = tint('#cfcdc6'); for (let i = 0; i < n; i++) { const a = i / n * 6.283, b = (i + 1) / n * 6.283, A = pt(a, .5, .12), B = pt(b, .5, .12); G.poly([C, A, B], [s * .8, .55, c * .8], [1, 0, 0], [0, 1, 0], 'plain', k); G.poly([C, B, A], [-s * .8, -.55, -c * .8], [1, 0, 0], [0, 1, 0], 'plain', tint('#8f8d86')); } G.beam([x, y - .3, z], [x + s * .55, y + .2, z + c * .55], .025, 'metal', IRON); }
export function hipRoof(G, x, z, hx, hz, y, rise, layer = 'roof') {
  const m = Math.min(hx, hz), rx = hx - m, rz = hz - m, A = [[x - hx, y, z + hz], [x + hx, y, z + hz], [x + hx, y, z - hz], [x - hx, y, z - hz]], R = [[x - rx, y + rise, z + rz], [x + rx, y + rise, z + rz], [x + rx, y + rise, z - rz], [x - rx, y + rise, z - rz]], l = Math.hypot(m, rise), ny = m / l, nh = rise / l, q = l / m;
  for (const [i, n, u, v] of [[0, [0, ny, nh], [1, 0, 0], [0, 0, -q]], [1, [nh, ny, 0], [0, 0, -1], [-q, 0, 0]], [2, [0, ny, -nh], [-1, 0, 0], [0, 0, q]], [3, [-nh, ny, 0], [0, 0, 1], [q, 0, 0]]]) { const j = (i + 1) % 4; G.poly([A[i], A[j], R[j], R[i]], n, u, v, layer, WHITE); }
  const cap = tint('#d98a66'); for (let i = 0; i < 4; i++) G.beam(A[i].map((v, k) => v + (k === 1 ? .05 : 0)), R[i], .24, 'plain', tint('#9b4a30'), .16); if (rx > .1) G.beam(R[0], R[1], .28, 'plain', tint('#9b4a30'), .2); if (rz > .1) G.beam(R[1], R[2], .28, 'plain', tint('#9b4a30'), .2);
  G.box(x - hx, x + hx, y - .16, y, z - hz, z + hz, 'timber', tint('#8a6748'), 't'); // eaves and soffit
  for (const [a, b] of [[A[0], A[1]], [A[1], A[2]], [A[2], A[3]], [A[3], A[0]]]) { const n = Math.round(Math.hypot(b[0] - a[0], b[2] - a[2]) / .22), ox = Math.sign(b[2] - a[2]) * -1, oz = Math.sign(b[0] - a[0]); G.detail(1); for (let i = 0; i < n; i++) { const t = (i + .5) / n, px = a[0] + (b[0] - a[0]) * t, pz = a[2] + (b[2] - a[2]) * t; G.beam([px - ox * .2, y + .10, pz - oz * .2], [px + ox * .10, y + .02, pz + oz * .10], .15, 'plain', tint(i % 3 ? '#a5502f' : '#bb6a45'), .1); } G.detail(0); }
}
export function bougainvillea(G, x, w, h, r) { const f = G.F; G.beam([x, 0, .1], [x, h * .7, .1], .07, 'bark', tint('#8a7358')); const n = Math.round(12 + h * 7); for (let i = 0; i < n; i++) { const t = Math.sqrt(r()), y = h * (.35 + .75 * t), xx = x + r.range(-1, 1) * w * t, s = r.range(.4, .75), z = .12 + r() * .4, a = r.range(-.5, .5), c = Math.cos(a) * s, q = Math.sin(a) * s, N = [xx - x, .6, 1.1]; const l = Math.hypot(...N); G.card('leaf', r.chance(.72) ? 'flower' : 'broad', [[xx - c, y - s, z - q], [xx + c, y - s, z + q], [xx + c, y + s, z + q], [xx - c, y + s, z - q]], N.map((v) => v / l), tint('#ffffff', r.range(.75, 1)), 255, 0, r() * 255, [10, 10, 26, 26], r.chance(.5)); } }

function office(G, l, q, W, r, front, g0, fh, top, c, s) {
  const fr = tint(s.frame), style = l.id % 3; G.wall(-W / 2, W / 2, 0, .5, 0, 'travertine', tint('#8b8a86')); G.pane(-W / 2 + .3, W / 2 - .3, .5, g0 - .5, -.02, 2, l.id * 3, .85, 6); G.wall(-W / 2, -W / 2 + .3, .5, g0, 0, 'travertine', c); G.wall(W / 2 - .3, W / 2, .5, g0, 0, 'travertine', c); G.box(-W / 2, W / 2, g0 - .5, g0, -.02, .12, 'travertine', c, 'f');
  for (let x = -W / 2 + .3; x < W / 2; x += (W - .6) / Math.round(W / 4)) G.box(x - .25, x + .25, 0, g0, -.02, .35, 'travertine', c, 'fbt');
  for (let f = 1; f < l.floors; f++) { const y = g0 + (f - 1) * fh; G.box(-W / 2, W / 2, y, y + .85, 0, style === 1 ? .28 : .04, style === 0 ? 'metal' : 'concrete', c, style === 1 ? 'f' : 'flrtb'); G.pane(-W / 2, W / 2, y + .85, y + fh, -.03, 2, l.id * 7 + f * 5, .38, 6); }
  const step = style === 2 ? 2.4 : 1.4, n = Math.round(W / step), d = style === 1 ? .1 : style === 2 ? .45 : .16; for (let i = 0; i <= n; i++) { const x = -W / 2 + i * W / n, w = style === 2 ? .32 : .05; G.box(Math.max(-W / 2, x - w), Math.min(W / 2, x + w), g0, top, 0, d, style === 2 ? 'concrete' : 'metal', style === 2 ? c : fr, 'fbt'); }
  G.box(-W / 2, W / 2, top, top + 1.2, -.3, .3, 'metal', c, ''); 
  if (front) { G.box(-3.4, 3.4, 3.3, 3.5, 0, 2.4, 'metal', fr, 'f'); for (const x of [-3.2, 3.2]) G.beam([x, 3.5, 2.2], [x, 5, 0], .05, 'metal', fr); G.wall(-1.6, 1.6, .15, 3, .02, 'metal', tint('#2a2f31')); G.pane(-1.45, -.05, .15, 2.9, .04, 1, l.id, 1, 5); G.pane(.05, 1.45, .15, 2.9, .04, 1, l.id, 1, 5); signBoard(G, l.id % 2 ? 20 : 21, 0, 4.0, 4.4, .3, 1); }
}
function garage(G, l, q, r) { // Fahmy Garage: three bays, saw-tooth of roller doors, painted fascia
  const W = q.W, s = { trim: '#d8cfba', frame: '#2b3033', shut: '#a83f22' }; if (q.sd !== 'W') { G.wall(-W / 2, W / 2, 0, 5.6, 0, 'brick', WHITE); return; }
  const n = 5, b = W / n, ops = []; for (let i = 0; i < n; i++) { const c = (i + .5 - n / 2) * b; if (i === 2) { ops.push({ c, w: l.room.dw, h: l.room.dh, y: 0, type: 'open', d: l.room.t, frame: '#f39a2e' }); continue; } ops.push(i === 0 ? { c, w: b - 1.6, h: 2.9, y: 0, kind: 1, lit: 1, seed: 9, d: .3, frame: '#1f2f3a', riser: 'metal' } : { c, w: b - 1.3, h: 3.6, y: 0, kind: 1, type: i === 2 ? 'roll' : 'bay', tint: '#c9712f', lit: 1, seed: i * 31, d: .5, depth: 8 }); }
  strip(G, W, 0, 5.6, ops.map((o) => o.type === 'bay' ? { ...o, type: 'roll', tint: '#1b1a18' } : o), 0, 'brick', WHITE, s, .7, 1);
  for (const o of ops) if (o.type === 'open') G.box(o.c - o.w / 2, o.c + o.w / 2, o.h - .35, o.h, -.3, -.06, 'shutter', tint('#c9712f'), 'b'); else if (o.type === 'bay') { G.pane(o.c - o.w / 2, o.c + o.w / 2, 0, o.h, -.3, 1, o.seed, 1, 8); G.box(o.c - o.w / 2, o.c + o.w / 2, o.h - .55, o.h, -.29, -.1, 'shutter', tint('#c9712f'), 'fb'); }
  G.box(-W / 2, W / 2, 4.1, 5.5, 0, .22, 'metal', tint('#1f2f3a'), 'f'); G.box(-W / 2, W / 2, 4.02, 4.14, 0, .26, 'metal', tint('#f39a2e'), 'f'); G.poster('sign', 'sign1', 0, 4.82, 5.0, 1.25, .235, 0, WHITE, 255, 1); G.box(-W / 2, W / 2, 5.6, 5.8, -.2, .3, 'concrete', CONC, '');
  G.poster('decal', 'poster3', -W / 2 + .9, 1.6, .6, .8, .012); G.poster('decal', 'poster2', b * 1.0, 1.7, .6, .8, .012, .04);   // forecourt canopy over the pumps
  const f = { ...G.F }; G.frame(0, 0, 0, 0); for (const o of ops) G.ground('stain', q.x - 4 + r() * 2, q.z + o.c, r() * 6, 3.5, 3.5, .163); G.frame(90.6, .15, 10, -PI / 2); for (const x of [-6, 6]) G.box(x - .16, x + .16, 0, 4.6, -.16, .16, 'metal', tint('#e8e3d6'), 'bt'); G.box(-8.5, 8.5, 4.6, 5.1, -2.9, 2.9, 'metal', tint('#e8e3d6'), ''); G.box(-8.55, 8.55, 4.72, 4.98, -2.95, 2.95, 'metal', tint('#d5672a'), 'tb'); for (const x of [-5, 0, 5]) G.lampBox(x - .6, x + .6, 4.54, 4.6, -.6, .6, tint('#fff2dc')); signBoard(G, 1, 0, 5.75, 4.6, 2.5, 1); G.F = f;
}

/** The Villa: white, red-tiled, balconies, far too large for its owner. */
function villa(G) {
  const { x, z } = VILLA.house, r = rng(909), s = { trim: '#f4ede0', frame: '#6b4a30', shut: '#5f7d6a' }, wc = tint('#f6f0e4'), tr = tint('#e9dfcb'); G.at(x, z);
  const F = 4.0, F2 = 3.6, sides = [['S', x, z + 8, 24], ['N', x, z - 8, 24], ['E', x + 12, z, 16], ['W', x - 12, z, 16]];
  for (const [d, a, b, W] of sides) {
    G.frame(a, .05, b, H[d]); const n = Math.round(W / 4), bw = W / n, g = [], u = [];
    for (let i = 0; i < n; i++) { const c = (i + .5 - n / 2) * bw, mid = d === 'S' && (i === 2 || i === 3);
      if (d === 'S' && i === 2) { g.push({ c: 0, w: villaRoom.dw, h: villaRoom.dh, y: .3, rise: .7, type: 'open', frame: '#7a4d30', d: villaRoom.t }); u.push(...[-2, 2].map((c) => ({ c, w: 1.5, h: 2.6, y: .03, rise: .6, seed: c * 17 + 90, lit: .7, bars: 2, sill: 0, head: 1, shut: 1 }))); continue; } if (d === 'S' && i === 3) continue;
      if (d === 'E' && Math.abs(c) < 6.1) { u.push({ c, w: 1.3, h: 2.0, y: .7, rise: .55, seed: i * 40 + 9, shut: 1, bars: 2, head: 1 }); continue; }
      g.push(mid ? { c, w: 2.1, h: 3.0, y: 0, rise: .9, type: i === 2 ? 'door' : 'door', tint: '#7a4d30', d: .35 } : { c, w: 1.6, h: 2.5, y: .55, rise: .7, seed: i * 31 + 3, lit: .7, bars: 2, head: 1, shut: 0, d: .28 });
      u.push(mid || (d === 'S' && (i === 0 || i === 5)) || d === 'N' ? { c, w: 1.5, h: 2.6, y: .03, rise: .6, seed: i * 17 + 50, lit: .7, bars: 2, sill: 0, head: 1, shut: 1 } : { c, w: 1.3, h: 2.0, y: .7, rise: .55, seed: i * 23 + 80, lit: .6, bars: 2, head: 1, shut: 1 });
      if (d === 'S' && (i === 0 || i === 5)) balcony(G, c, 3.2, F + .04, 0, 1.25, 'stone', tr, tr);
    }
    strip(G, W, 0, F, g, 0, 'plaster', wc, s, .8, 1); strip(G, W, F, F2, u, 0, 'plaster', wc, s, 1, .85); for (const [p, q] of d === 'S' ? [[-W / 2 - .08, -1.35], [1.35, W / 2 + .08]] : [[-W / 2 - .08, W / 2 + .08]]) G.box(p, q, 0, .5, 0, .1, 'ashlar', tint('#d9ccb0'), 'fb'); moulding(G, W, F - .12, 0, BAND, 'plaster', tr); moulding(G, W, F + F2 - .5, 0, CORNICE, 'plaster', tr);
    for (const q of [-1, 1]) for (let k = 0; k < 14; k++) { const w = k % 2 ? .55 : .35; G.box(q > 0 ? W / 2 - w : -W / 2, q > 0 ? W / 2 : -W / 2 + w, .5 + k * .5, .97 + k * .5, 0, .06, 'ashlar', tint('#efe4cc'), 'f'); }
    G.card('decal', 'shade', [[-W / 2, .03, 1.4], [W / 2, .03, 1.4], [W / 2, .03, 0], [-W / 2, .03, 0]], [0, 1, 0], WHITE, 220); if (d !== 'S') for (let k = 0; k < 2; k++) bougainvillea(G, r.range(-.45, .45) * W, 1.3, r.range(3, 6), r);
  }
  G.frame(x, .05, z, 0); hipRoof(G, 0, 0, 13, 9, F + F2 + .05, 4.2);
  for (const [a, b] of [[-6, -3], [7, 2]]) { G.cube(a, F + F2 + .8, b, 1.1, 3.6, 1.1, 'plaster', wc); G.cube(a, F + F2 + 4.4, b, 1.35, .2, 1.35, 'ashlar', STONE, ''); hipRoof(G, a, b, .75, .75, F + F2 + 4.95, .45); }
  // roof turret
  G.cube(0, F + F2 + 2.6, 0, 4.2, 4.2, 4.2, 'plaster', wc); hipRoof(G, 0, 0, 2.7, 2.7, F + F2 + 6.8, 1.6); for (const [h, dx, dz] of [[0, 0, 2.1], [PI, 0, -2.1], [PI / 2, 2.1, 0], [-PI / 2, -2.1, 0]]) { G.frame(x + dx, F + F2 + 5.0, z + dz, h); for (const q of [-1, 0, 1]) { G.pane(q * 1.15 - .4, q * 1.15 + .4, 0, 1.5, .015, 0, q + 60, .9, 3, .4); G.box(q * 1.15 - .5, q * 1.15 + .5, -.12, 0, 0, .12, 'plaster', tr, 'f'); } }
  // portico with terrace over
  G.frame(x, .05, z + 8, 0); G.box(-5, 5, 0, .3, 0, 4.2, 'travertine', WHITE, 'fb'); for (let k = 0; k < 2; k++) G.box(-2.6 - .35 * k, 2.6 + .35 * k, 0, .2 - k * .1, 4.2, 4.65 + .45 * k, 'travertine', WHITE, 'fb');
  for (const c of [-4.5, -1.75, 1.75, 4.5]) { G.lathe(c, 3.75, [[.33, .3], [.33, .42], [.27, .5], [.27, .6], [.22, 3.1], [.3, 3.2], [.32, 3.35], [.001, 3.35]], 14, 'travertine', WHITE); G.cube(c, .3, 3.75, .72, .1, .72, 'travertine', WHITE); G.cube(c, 3.35, 3.75, .7, .12, .7, 'travertine', WHITE, ''); }
  G.box(-5, 5, 3.47, F, 0, 4.2, 'plaster', wc, 'f'); moulding(G, 10, F - .16, 4.2, BAND, 'plaster', tr); G.box(-5.05, 5.05, F, F + .04, 0, 4.25, 'travertine', WHITE, 'fb'); railing(G, -4.85, 4.85, F + .04, 0, 4.05, 'stone', tr);
  G.poster('sign', 'tagE', 0, F + .62, 1.95, 1.42, 4.25, 0, WHITE, 255, 1); // his logo, hung over the balustrade
  for (const c of [-4.5, 4.5]) { G.lampBox(c - .12, c + .12, 2.2, 2.6, 4.05, 4.25, tint('#ffd59a')); } G.poster('sign', 'sign24', 0, 3.72, 1.9, .42, 4.31, 0, WHITE, 255, 1);
  // side wing
  for (const [d, a, b, W] of [['S', x + 15.5, z + 5, 7], ['N', x + 15.5, z - 6, 7], ['E', x + 19, z - .5, 11]]) { G.frame(a, .05, b, H[d]); const n = d === 'E' ? 3 : 2, o = []; for (let i = 0; i < n; i++) o.push({ c: (i + .5 - n / 2) * W / n, w: 1.9, h: 2.7, y: 0.02, rise: .9, seed: i * 51 + 7, lit: .9, bars: 2, sill: 0, head: 1, d: .3, depth: 6 }); strip(G, W, 0, 3.9, o, 0, 'plaster', wc, s, .8, .9); }
  G.frame(x + 15.5, .05, z - .5, 0); hipRoof(G, 0, 0, 4.1, 6.1, 3.95, 1.6);
}
export function drawBuildings(G) { shopN = 2; for (const l of lots) drawLot(G, l); villa(G); G.detail(0); }
export { strip, moulding, signBoard, opening };
