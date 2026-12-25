// Roads, pavements, markings, villa grounds, sea wall, distant town and hills.
import * as THREE from 'three';
import { rng } from './rng.js';
import { V, H, ROUNDABOUT as RB, VILLA, PROMENADE as PR, ALLEY, CITY, blocks, outer, outline, BIG, FLOOR_Y } from './layout.js';
import { PAVE, PAD } from './heights.js';
import { drawCoast } from './shore.js';
import { drawBackdrop } from './backdrop.js';
import { drawMonorail, drawMarina } from './landmarks.js';
import { tint, WHITE } from './geo.js';
export { groundHeight } from './heights.js';
import { strip, moulding } from './buildings.js';
const PAVEC = tint('#ffe9c4'), PI = Math.PI, Y = [0, 1, 0], X = [1, 0, 0], NZ = [0, 0, -1];

function slab(G, pts, y, layer, c, kerb = true) { // kerb: true or a list of edge flags
  const f = THREE.ShapeUtils.triangulateShape(pts.map((p) => new THREE.Vector2(p[0], -p[1])), []); for (const t of f) G.poly(t.map((i) => [pts[i][0], y, pts[i][1]]), Y, X, NZ, layer, c);
  if (!kerb) return; G.kind = 0; const n = pts.length, kc = tint('#cdc8bd'); for (let i = 0; i < n; i++) { if (kerb !== true && !kerb[i]) continue; const a = pts[i], b = pts[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l < .01) continue; const tx = (b[0] - a[0]) / l, tz = (b[1] - a[1]) / l, nx = -tz, nz = tx; const m = Math.max(1, Math.round(l / 1.6)); for (let k = 0; k < m; k++) { const p = [a[0] + tx * l * k / m, a[1] + tz * l * k / m], q = [a[0] + tx * l * (k + 1) / m, a[1] + tz * l * (k + 1) / m], h = kc.map((v) => v * (.86 + .2 * (((i * 7 + k * 13) % 5) / 5))); G.poly([[p[0], 0, p[1]], [q[0], 0, q[1]], [q[0], y + .012, q[1]], [p[0], y + .012, p[1]]], [nx, 0, nz], [tx, 0, tz], Y, 'concrete', h, [.6, .6, 1, 1]); G.poly([[p[0], y + .012, p[1]], [q[0], y + .012, q[1]], [q[0] - nx * .24, y + .012, q[1] - nz * .24], [p[0] - nx * .24, y + .012, p[1] - nz * .24]], Y, X, NZ, 'concrete', h); } } G.kind = 1;
}
function field(G, x0, x1, z0, z1, y, layer, c, step = 35) { const ax = Math.max(1, Math.round((x1 - x0) / step)), az = Math.max(1, Math.round((z1 - z0) / step)); for (let i = 0; i < ax; i++) for (let j = 0; j < az; j++) { const a = x0 + (x1 - x0) * i / ax, b = x0 + (x1 - x0) * (i + 1) / ax, d = z0 + (z1 - z0) * j / az, e = z0 + (z1 - z0) * (j + 1) / az; G.at((a + b) / 2, (d + e) / 2); G.poly([[a, y, e], [b, y, e], [b, y, d], [a, y, d]], Y, X, NZ, layer, c); } }

export function drawGround(G) {
  const r = rng(303); G.frame(0, 0, 0, 0); G.kind = 1; const HB = [V.herring.x - V.herring.w / 2, V.herring.x + V.herring.w / 2], ZS = PR.z0 + .1;
  field(G, HB[0], HB[1], -178, ZS, 0, 'herringbone', tint('#fffaf0')); field(G, HB[1], 226, -180, ZS, 0, 'asphalt', tint('#f4efe6')); field(G, -170, HB[0], 46, ZS, 0, 'asphalt', tint('#f4efe6'));
  // block slabs
  for (const b of blocks) { G.at((b.x0 + b.x1) / 2, (b.z0 + b.z1) / 2); const o = outline(b); slab(G, o, FLOOR_Y, b.open ? 'travertine' : 'paving', b.open ? tint('#f0e2c6') : PAVEC); if (b.alley) { G.poly([[b.x0, .156, ALLEY.z + 3.5], [b.x1, .156, ALLEY.z + 3.5], [b.x1, .156, ALLEY.z - 3.5], [b.x0, .156, ALLEY.z - 3.5]], Y, X, NZ, 'setts', tint('#d8d2c4')); } if (b.parking) { const p = b.parking; G.poly([[p.x0 + .4, .157, p.z1], [p.x1, .157, p.z1], [p.x1, .157, p.z0 + .4], [p.x0 + .4, .157, p.z0 + .4]], Y, X, NZ, 'asphalt', tint('#dcdcdc')); } }
  { const p = [84.3, 96.2, .4, 30.6]; G.at(90, 14); G.poly([[p[0], .157, p[3]], [p[1], .157, p[3]], [p[1], .157, p[2]], [p[0], .157, p[2]]], Y, X, NZ, 'concrete', tint('#c9c4ba')); }
  // outer pavements
  const rect = (x0, x1, z0, z1, layer = 'paving') => { const n = Math.max(1, Math.round((z1 - z0) / 60)), m = Math.max(1, Math.round((x1 - x0) / 60)); for (let j = 0; j < n; j++) for (let i = 0; i < m; i++) { const a = x0 + (x1 - x0) * i / m, b = x0 + (x1 - x0) * (i + 1) / m, c = z0 + (z1 - z0) * j / n, d = z0 + (z1 - z0) * (j + 1) / n; G.at((a + b) / 2, (c + d) / 2); slab(G, [[a, c], [a, d], [b, d], [b, c]], FLOOR_Y, layer, layer === 'paving' ? PAVEC : tint('#f2dfba'), [i === 0, j === n - 1, i === m - 1, j === 0]); } };
  for (const p of PAVE) rect(...p); for (const b of outer) { const o = outline(b); for (let i = 0; i < 1; i++) { G.at((b.kx0 + b.kx1) / 2, b.kz1 - 30); slab(G, o, FLOOR_Y, 'paving', PAVEC); } } G.at(PAD.cx, PAD.cz); slab(G, PAD.pts.slice().reverse(), FLOOR_Y, 'paving', PAVEC);
  rect(-262, 224.7, PR.z0, PR.z1 + .4, 'setts');
  // promenade: travertine path in the middle
  for (let x = -150 - 71.2; x < 224.7 - 35; x += 35.6) { G.at(x + 17, 160); G.poly([[x, .157, 162.4], [x + 35.6, .157, 162.4], [x + 35.6, .157, 156.8], [x, .157, 156.8]], Y, X, NZ, 'travertine', tint('#e8dcc4')); }
  // roundabout island
  G.at(RB.x, RB.z); { const n = 28, ring = (R) => Array.from({ length: n }, (_, i) => [Math.sin(i / n * 2 * PI) * R, RB.z + Math.cos(i / n * 2 * PI) * R]); slab(G, ring(RB.island), .13, 'setts', tint('#ecd9b4')); G.kind = 0; slab(G, ring(RB.island - 1.6), .5, 'grass', WHITE); G.kind = 1; }
  G.kind = 0;
  // ---- paint ----
  const P = (x, z, h, w, l, c = 'paint', a = 235) => { G.at(x, z); G.ground(c, x, z, h, w, l, .010, WHITE, a, c.startsWith('paint') ? [0, Math.min(1, w / 1.2), 0, Math.min(1, l / 2)] : null); };
  const roads = [...Object.entries(V).filter(([n]) => n !== 'herring').map(([n, v]) => [n, 1, v.x, v.z0, v.z1, v.w, Object.values(H)]), ...Object.entries(H).map(([n, h]) => [n, 0, h.z, h.x0, h.x1, h.w, Object.values(V)])];
  for (const [name, vert, c, a, b, w, cr] of roads) {
    const st = cr.map((q) => [vert ? q.z : q.x, q.w / 2]).filter((q) => q[0] >= a - 1 && q[0] <= b + 1).sort((p, q) => p[0] - q[0]), h0 = vert ? 0 : PI / 2, pt = (t, o) => vert ? [c + o, t] : [t, c + o];
    for (let i = 0; i + 1 < st.length; i++) {
      const round = (q) => (name === 'avenue' && q[0] === H.central.z) || (name === 'central' && q[0] === 0), c0 = round(st[i]) ? 24.2 : st[i][1] + 5.6, c1 = round(st[i + 1]) ? 24.2 : st[i + 1][1] + 5.6, s = st[i][0] + c0, e = st[i + 1][0] - c1, L = e - s - 6, fs = s + 7, fe = e - 7;
      if (w >= BIG) { for (const o of [-.14, .14]) for (let t = s + 3; t < e - 3; t += 3) P(...pt(t + 1.5, o), h0, .1, 3); for (const o of [-w / 4, w / 4]) for (let t = s + 4; t < e - 5; t += 7) P(...pt(t + 1.5, o), h0, .13, 3); } else for (let t = s + 3; t < e - 3; t += 7) P(...pt(t + 1.5, 0), h0, .14, 3);
      for (const o of [-1, 1]) for (let t = fs; t < fe - 3; t += 6) P(...pt(t + 3, o * (w / 2 - .32)), h0, .09, 6, r.chance(.2) ? 'paintY' : 'paint', 190);
      for (const [t, sg] of [[s, 1], [e, -1]]) { for (let k = -w / 2 - .7; k < w / 2 + .9; k += 1.15) P(...pt(t - sg * 1.4, k + .25), h0, .55, 2.9); P(...pt(t + sg * .9, sg > 0 ? w / 4 * (vert ? 1 : -1) : w / 4 * (vert ? -1 : 1)), h0, w / 2 - .5, .34); const side = (sg > 0) === !!vert ? 1 : -1; const [ax, az] = pt(t + sg * 9, side * w / 4); if (r.chance(.75)) P(ax, az, vert ? (sg > 0 ? PI : 0) : (sg > 0 ? -PI / 2 : PI / 2), 1.6, 4, r.chance(.5) ? 'arrow' : 'arrowS'); }
      // wear: tyre marks, cracks, stains, manholes
      for (let t = s; t < e; t += r.range(9, 17)) { const k = r.pick(['stain', 'crack', 'manhole', 'tyre', 'tyre2', 'stain', 'litter']), o = r.range(-.4, .4) * w, z = { stain: [3, 3], crack: [3.4, 3.4], manhole: [.8, .8], tyre: [2.0, 11], tyre2: [2.2, 13], litter: [3, 3] }[k]; const [px, pz] = pt(t, k.startsWith('tyre') ? Math.sign(o) * w / 4 : o); G.at(px, pz); if (k.startsWith('tyre')) { G.ground(k, px, pz, h0 + PI / 2 + r.range(-.05, .05), z[1], z[0], .011, WHITE, 220); } else G.ground(k, px, pz, r() * 6, z[0], z[1], .011, WHITE, k === 'manhole' ? 255 : 200); }
      for (const o of [-1, 1]) for (let t = s + 9; t < e - 8; t += 24) { const [px, pz] = pt(t, o * (w / 2 - .28)); G.at(px, pz); G.ground('drain', px, pz, h0, .42, .8, .012); G.ground('litter', px + r() - .5, pz, r() * 6, 1.6, 1.6, .013); }
    }
  }
  for (let z = -168; z < 140; z += r.range(8, 15)) { const x = V.herring.x + r.range(-6, 6), k = r.pick(['stain', 'manhole', 'tyre', 'litter', 'stain', 'tyre2']); G.at(x, z); if (k.startsWith('tyre')) G.ground(k, V.herring.x + r.pick([-3.4, 3.4]), z, PI / 2 + r.range(-.06, .06), 12, 2.1, .011, WHITE, 200); else G.ground(k, x, z, r() * 6, k === 'manhole' ? .8 : 3, k === 'manhole' ? .8 : 3, .011, WHITE, k === 'manhole' ? 255 : 170); }
  for (const s of [-1, 1]) for (let z = -152; z < 126; z += 12) if (Math.abs(z + 28) > 20 && Math.abs(z - 58) > 18) { G.at(-130, z); G.ground('litter', -130 + s * 7.1, z, r() * 6, 2, 2, .012); }
  for (let a = 0; a < 2 * PI; a += .19) P(Math.sin(a) * RB.lane, RB.z + Math.cos(a) * RB.lane, a + PI / 2, .13, 1.3); for (let i = 0; i < 4; i++) { const a = i * 1.57 + .7; G.at(0, RB.z); G.ground('tyre2', Math.sin(a) * 18.4, RB.z + Math.cos(a) * 18.4, a, 9, 2, .012, WHITE, 230); }
  // car park bays
  for (const [x, d] of [[134.6, 1], [166.6, -1]]) for (let z = 71; z < 103; z += 3) { G.at(x, z); G.ground('paint', x, z - .5 + .5, PI / 2, .11, 5, .17, WHITE, 230, [0, .1, 0, 1]); }
  // block pavements: litter, drains
  for (const b of blocks) for (let i = 0; i < 26; i++) { const vert = r.chance(.6), x = vert ? r.pick([b.kx0 + 1.4, b.kx1 - 1.4]) : b.kx1 - b.kx0 < 26 ? b.kx0 + 9 : r.range(b.kx0 + 13, b.kx1 - 13), z = vert ? r.range(b.kz0 + 14, b.kz1 - 14) : r.pick([b.kz0 + 1.4, b.kz1 - 1.4]); G.at(x, z); G.ground(r.pick(['litter', 'stain', 'litter', 'crack']), x, z, r() * 6, 1.9, 1.9, .165, WHITE, 170); }
  villaGrounds(G, r); drawCoast(G, r); drawBackdrop(G); G.kind = 0; drawMonorail(G); drawMarina(G);
}

function villaGrounds(G, r) {
  const W = VILLA, g = W.southGate, w = W.westGate, f = W.fountain; G.kind = 1; field(G, W.x0, W.x1, W.z0, W.z1, .05, 'grass', WHITE);
  G.at(W.house.x, -110); const y = .066, gr = tint('#efe4cf'), q = (x0, x1, z0, z1, l = 'gravel') => G.poly([[x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0]], Y, X, NZ, l, gr);
  q(g.x - 4.5, g.x + 4.5, f.z + 12, -37 + .2); q(79.9, f.x - 12, w.z - 4, w.z + 4); { const n = 40, p = []; for (let i = 0; i < n; i++) p.push([f.x + Math.sin(i / n * 2 * PI) * 14.5, y + .003, f.z + Math.cos(i / n * 2 * PI) * 14.5]); G.poly(p, Y, X, NZ, 'gravel', gr); } q(W.house.x - 9, W.house.x + 9, W.house.z + 8, f.z - 8); G.kind = 0;
  for (let z = -50; z > -92; z -= 1.2) for (const s of [-1, 1]) G.box(g.x + s * 4.6 - .1, g.x + s * 4.6 + .1, .04, .2, z - .58, z + .58, 'ashlar', tint('#d9ccb0'), 'b'); for (let i = 0; i < 64; i++) { const a = i / 64 * 2 * PI, x = f.x + Math.sin(a) * 14.6, z = f.z + Math.cos(a) * 14.6; if ((Math.abs(x - g.x) < 5 && z > f.z) || (Math.abs(z - w.z) < 4.6 && x < f.x) || (Math.abs(x - W.house.x) < 9.5 && z < f.z)) continue; G.frame(x, 0, z, a); G.box(-.68, .68, .04, .2, -.11, .11, 'ashlar', tint('#d9ccb0'), 'b'); } G.frame(0, 0, 0, 0);
  // pool with travertine deck
  const p = W.pool, D = 3.6; G.at(p.x, p.z); for (const [a, b, c, d] of [[-p.hx - D, p.hx + D, p.hz, p.hz + D], [-p.hx - D, p.hx + D, -p.hz - D, -p.hz], [-p.hx - D, -p.hx, -p.hz, p.hz], [p.hx, p.hx + D, -p.hz, p.hz]]) G.box(p.x + a, p.x + b, .05, .16, p.z + c, p.z + d, 'travertine', WHITE, 'b'); G.box(p.x - p.hx - .2, p.x + p.hx + .2, .16, .24, p.z - p.hz - .2, p.z - p.hz + .12, 'ashlar', tint('#efe6d6'), 'b'); G.box(p.x - p.hx - .2, p.x + p.hx + .2, .16, .24, p.z + p.hz - .12, p.z + p.hz + .2, 'ashlar', tint('#efe6d6'), 'b'); for (const s of [-1, 1]) G.box(p.x + s * p.hx - .16, p.x + s * p.hx + .16, .16, .24, p.z - p.hz, p.z + p.hz, 'ashlar', tint('#efe6d6'), 'b');
  G.sheet('water', p.x - p.hx, p.x + p.hx, p.z - p.hz, p.z + p.hz, .13);
  // boundary wall: rendered, coped, with piers, tags thick on the street side
  const run = (x0, z0, x1, z1, h) => { const l = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(l / 12)); for (let i = 0; i < n; i++) { const t = (i + .5) / n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t, L = l / n; G.at(x, z).frame(x, 0, z, h); const wc = tint('#efe4cc'); G.wall(-L / 2, L / 2, 0, .6, .03, 'ashlar', tint('#cdbd98'), .7, 1); G.wall(-L / 2, L / 2, .55, 2.6, 0, 'plaster_old', wc); G.poly([[L / 2, 0, -.5], [-L / 2, 0, -.5], [-L / 2, 2.6, -.5], [L / 2, 2.6, -.5]], [0, 0, -1], X, Y, 'plaster_old', wc); G.box(-L / 2, L / 2, 2.6, 2.78, -.6, .1, 'ashlar', tint('#d9ccb0'), ''); G.poly([[-L / 2, 2.78, .1], [L / 2, 2.78, .1], [L / 2, 2.98, -.25], [-L / 2, 2.98, -.25]], [0, .87, .5], X, [0, 0, -1], 'roof', WHITE); G.poly([[L / 2, 2.78, -.6], [-L / 2, 2.78, -.6], [-L / 2, 2.98, -.25], [L / 2, 2.98, -.25]], [0, .87, -.5], [-1, 0, 0], [0, 0, 1], 'roof', WHITE); G.box(L / 2 - .32, L / 2 + .32, 0, 3.05, -.62, .12, 'plaster', wc, 'b'); G.box(L / 2 - .42, L / 2 + .42, 3.05, 3.2, -.72, .22, 'ashlar', STONEC, ''); if (r.chance(.8)) { const k = r.pick(['tagA', 'tagA', 'tagB', 'tagC', 'tagD', 'tagA']), s = { tagA: [2.7, 2], tagB: [2.6, 1.3], tagC: [1.5, 1.5], tagD: [1.2, 1.2] }[k]; G.poster('decal', k, r.range(-.3, .3) * L, 1.45, ...s, .015, r.range(-.06, .06)); } if (r.chance(.6)) for (let k = 0; k < 3; k++) G.poster('decal', 'poster' + r.int(0, 2), L * .32 + k * .6 - .6, 1.6, .55, .74, .016, r.range(-.06, .06)); G.card('decal', 'shade', [[-L / 2, .16, 1], [L / 2, .16, 1], [L / 2, .16, 0], [-L / 2, .16, 0]], Y, WHITE, 180); } };
  const STONEC = tint('#d9ccb0'); run(W.x0 + W.cut, W.z1, g.x - g.w / 2, W.z1, 0); run(W.x0, W.z1 - W.cut, W.x0 + W.cut, W.z1, -PI / 4); run(g.x + g.w / 2, W.z1, W.x1, W.z1, 0); run(W.x0, W.z0, W.x0, w.z - w.w / 2, -PI / 2); run(W.x0, w.z + w.w / 2, W.x0, W.z1 - W.cut, -PI / 2); run(W.x1, W.z1, W.x1, W.z0, PI / 2); run(W.x1, W.z0, W.x0, W.z0, PI);
  // gates: stone piers, open wrought-iron leaves
  for (const [x, z, h, half] of [[g.x, W.z1, 0, g.w / 2], [W.x0, w.z, -PI / 2, w.w / 2]]) { G.at(x, z).frame(x, 0, z, h); const I = tint('#1d1b22'); for (const s of [-1, 1]) { const c = s * (half + .45); G.box(c - .55, c + .55, 0, 4.1, -.85, .25, 'ashlar', tint('#efe4cc'), 'b'); G.box(c - .72, c + .72, 4.1, 4.32, -1.02, .42, 'ashlar', STONEC, ''); G.lathe(c, -.3, [[.3, 4.32], [.16, 4.46], [.18, 4.5], [.3, 4.6], [.36, 4.76], [.36, 4.88], [.3, 5.04], [.18, 5.14], [.001, 5.18]], 16, 'plain', tint('#e8dcc4')); G.lampBox(c - .14, c + .14, 2.8, 3.25, .27, .5, tint('#ffd59a')); G.poster(s < 0 ? 'sign' : 'decal', s < 0 ? 'sign24' : 'tagC', c, 2.1, s < 0 ? 1.0 : .8, s < 0 ? .34 : .8, .262, 0, WHITE, 255, s < 0 ? 1 : 0); const hx = s * (half - .06), n = 17; for (let i = 0; i <= n; i++) { const t = i / n, zz = -.55 - t * (half - .3), top = 2.9 + Math.sin(t * PI / 2) * .8; G.beam([hx, .12, zz], [hx, top, zz], .045, 'metal', I); } for (const yy of [.2, 1.3, 2.75]) G.beam([hx, yy, -.5], [hx, yy, -.25 - half], .07, 'metal', I); } }
}
