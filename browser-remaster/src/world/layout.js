// Port Safir: the plan. Pure data, no three.js. All units are metres.
// +X = east (villa side), +Z = south (the sea).
import { rng } from './rng.js';
import { WATER, WALL, RAMPS, STAIRS, PIER, BOARDWALK, RADIO, DOCKS, MARINA, coastHeight } from './coast.js';

export const CITY = { minX: -152, maxX: 208, minZ: -205, maxZ: 171 }; // the first map; Headland Road and Harbour Road close loops either side
export const BOUNDS = { minX: -232, maxX: 322, minZ: -205, maxZ: 332 };

// Road centrelines and widths (kerb to kerb), `sw` = sidewalk width.
export const V = {
  herring: { x: -130, w: 15, sw: 4.5, z0: -170, z1: 142 },
  market: { x: -66, w: 13, sw: 4.5, z0: -170, z1: 142 },
  avenue: { x: 0, w: 18.5, sw: 5, z0: -170, z1: 142 },
  villaRd: { x: 72, w: 15.5, sw: 4.5, z0: -170, z1: 142 },
  east: { x: 182, w: 13.5, sw: 4.5, z0: -28, z1: 142 },
  west: { x: -162.5, w: 13, sw: 4.5, z0: 58, z1: 142 },     // Headland Road: Safir FM
  harbour: { x: 214.5, w: 14.5, sw: 4.5, z0: 58, z1: 142 }, // Harbour Road: the docks
};
export const H = {
  north: { z: -170, w: 14.5, sw: 4.5, x0: -130, x1: 72 },
  central: { z: -28, w: 18.5, sw: 5, x0: -130, x1: 182 },
  south: { z: 58, w: 13.5, sw: 4.5, x0: -162.5, x1: 214.5 },
  corniche: { z: 142, w: 18.5, sw: 5, x0: -162.5, x1: 214.5 },
};
export const KERB_R = 10;       // kerb radius of every street corner
export const BIG = 18;          // roads this wide have two lanes each way
export const ROUNDABOUT = { x: 0, z: -28, island: 8, outer: 23, walk: 26, lane: 15.5 };
export const VILLA = { x0: 83.5, x1: 206, z0: -205, z1: -41, cut: 3, southGate: { x: 140, w: 10 }, westGate: { z: -112, w: 9 }, house: { x: 146, z: -142 }, pool: { x: 182, z: -128, hx: 5, hz: 9 }, fountain: { x: 140, z: -108, r: 3.2 } };
export const PROMENADE = { z0: 151.25, z1: 170, wallZ0: 170, wallZ1: 171.2, water: WATER };
export const FLOOR_Y = 0.15;

const S = V, lots = [];
let lotId = 0;

function split(r, a, b, lo, hi) {
  const len = b - a; let n = Math.max(1, Math.round(len / ((lo + hi) / 2)));
  const w = Array.from({ length: n }, () => r.range(lo, hi)); const s = w.reduce((p, c) => p + c, 0);
  const out = []; let p = a; for (const k of w) { const q = p + (k / s) * len; out.push([p, q]); p = q; } out[n - 1][1] = b; return out;
}
function lot(o) { o.id = lotId++; o.seed = 1000 + o.id * 77; lots.push(o); return o; }

// Fills the edge of a block with buildings; each side: {d:depth, type, lo, hi, fl:[min,max]} or null (open side)
function fillBlock(r, x0, x1, z0, z1, side, notch = {}) {
  const { W, E, N, S: So } = side, nk = 9.5;
  const col = (sd, xa, xb, front) => {
    const za = z0 + (notch[front + 'N'] ? nk : 0), zb = z1 - (notch[front + 'S'] ? nk : 0);
    for (const [a, b] of split(r, za, zb, sd.lo, sd.hi)) lot({ type: sd.type, x0: xa, x1: xb, z0: a, z1: b, front, floors: r.int(...sd.fl) });
  };
  if (W) col(W, x0, x0 + W.d, 'W');
  if (E) col(E, x1 - E.d, x1, 'E');
  const xa = x0 + (W ? W.d : 0), xb = x1 - (E ? E.d : 0);
  const row = (sd, za, zb, front) => { for (const [a, b] of split(r, xa, xb, sd.lo, sd.hi)) lot({ type: sd.type, x0: a, x1: b, z0: za, z1: zb, front, floors: r.int(...sd.fl) }); };
  if (N) row(N, z0, z0 + N.d, 'N');
  if (So) row(So, z1 - So.d, z1, 'S');
}

const old = (d = 12, fl = [2, 3]) => ({ type: 'old', d, lo: 9, hi: 12.5, fl });
const mk = (d = 13, fl = [4, 6]) => ({ type: 'market', d, lo: 10, hi: 15, fl });
const mod = (d = 15, fl = [8, 13]) => ({ type: 'modern', d, lo: 17, hi: 24, fl });
const off = (d = 17, fl = [30, 48]) => ({ type: 'office', d, lo: 20, hi: 28, fl });
const cor = (d = 15, fl = [9, 14]) => ({ type: 'corniche', d, lo: 15, hi: 21, fl });

// City blocks (outer edge = back of the sidewalk). `slab` is the raised paved area, kerb to kerb.
const X = (v, s) => S[v].x + s * (S[v].w / 2 + S[v].sw), Z = (h, s) => H[h].z + s * (H[h].w / 2 + H[h].sw);
export const blocks = [], outer = [];
function block(name, va, vb, ha, hb, extra = {}) {
  const b = { name, x0: X(va, 1), x1: X(vb, -1), z0: Z(ha, 1), z1: Z(hb, -1), kx0: V[va].x + V[va].w / 2, kx1: V[vb].x - V[vb].w / 2, kz0: H[ha].z + H[ha].w / 2, kz1: H[hb].z - H[hb].w / 2, ...extra };
  blocks.push(b); return b;
}
// ---- kerb lines ----
// Every corner is an arc of KERB_R; where a block meets the roundabout the kerb follows the circle, with a flare of the same radius into each street.
const RB = ROUNDABOUT, half = V.avenue.w / 2, FL = { u: half + KERB_R }; FL.v = Math.sqrt((RB.outer + KERB_R) ** 2 - FL.u ** 2);
const byRing = (cx, cz) => Math.abs(cx - RB.x) < half + 1 && Math.abs(cz - RB.z) < half + 1;
const radius = (b, i) => Math.min(b.r ? b.r[i] : KERB_R, (b.kx1 - b.kx0) / 2, (b.kz1 - b.kz0) / 2); // i: nw, ne, se, sw
/** kerb line of a block, counter-clockwise on the plan (W side going south, S side east, ...) */
export function outline(b) {
  const arc = (cx, cz, R, a, e, n) => Array.from({ length: n + 1 }, (_, i) => { const t = a + (e - a) * i / n; return [cx + Math.sin(t) * R, cz + Math.cos(t) * R]; }), PI = Math.PI;
  const corner = (cx, cz, sx, sz, i, flip) => { // from the z-run edge to the x-run edge
    let p; if (byRing(cx, cz)) { const g = Math.atan2(FL.u, FL.v), q = (l) => l.map(([u, v]) => [RB.x + sx * u, RB.z + sz * v]); p = [...q(arc(FL.u, FL.v, KERB_R, -PI / 2, g - PI, 5)), ...q(arc(0, 0, RB.outer, g, PI / 2 - g, 5)), ...q(arc(FL.u, FL.v, KERB_R, g - PI, -PI / 2, 5).reverse().map(([u, v]) => [v, u]).reverse())]; }
    else { const R = radius(b, i); p = R < .1 ? [[cx, cz]] : Array.from({ length: 9 }, (_, k) => { const a = k / 8 * PI / 2; return [cx + sx * R * (1 - Math.cos(a)), cz + sz * R * (1 - Math.sin(a))]; }); }
    return flip ? p.reverse() : p; };
  const o = [...corner(b.kx0, b.kz1, 1, -1, 3), ...corner(b.kx1, b.kz1, -1, -1, 2, 1), ...corner(b.kx1, b.kz0, -1, 1, 1), ...corner(b.kx0, b.kz0, 1, 1, 0, 1)];
  return o.filter((q, i) => { const n = o[(i + 1) % o.length]; return Math.hypot(q[0] - n[0], q[1] - n[1]) > .02; });
}
/** metres inside the kerb of a block, negative outside */
export function kerbIn(b, x, z) {
  let m = Math.min(x - b.kx0, b.kx1 - x, z - b.kz0, b.kz1 - z); if (m <= 0) return m;
  const d = Math.hypot(x - RB.x, z - RB.z); if (d < RB.outer + 12) { m = Math.min(m, d - RB.outer); const p = Math.abs(x - RB.x), q = Math.abs(z - RB.z), u = Math.min(p, q), v = Math.max(p, q); if (v < FL.v && u / v < FL.u / FL.v) m = Math.min(m, KERB_R - Math.hypot(u - FL.u, v - FL.v)); return m; }
  const e = x - b.kx0 < b.kx1 - x, n = z - b.kz0 < b.kz1 - z, R = radius(b, n ? (e ? 0 : 1) : (e ? 3 : 2)), cx = R - (e ? x - b.kx0 : b.kx1 - x), cz = R - (n ? z - b.kz0 : b.kz1 - z); if (cx > 0 && cz > 0) m = Math.min(m, R - Math.hypot(cx, cz)); return m;
}
export const ALLEY = { z: -101, w: 7 };
{
  const r = rng(7), a0 = ALLEY.z - ALLEY.w / 2, a1 = ALLEY.z + ALLEY.w / 2;
  let b = block('A', 'herring', 'market', 'north', 'central', { alley: 1 });
  fillBlock(r, b.x0, b.x1, b.z0, a0, { W: old(), E: mk(), N: mk(12, [3, 4]), S: old(10) });
  fillBlock(r, b.x0, b.x1, a1, b.z1, { W: old(), E: mk(), N: old(10), S: mk(13, [3, 5]) });
  b = block('B', 'market', 'avenue', 'north', 'central', { alley: 1 });
  fillBlock(r, b.x0, b.x1, b.z0, a0, { W: mk(), E: mod(), N: mk(), S: mk(10, [3, 4]) });
  fillBlock(r, b.x0, b.x1, a1, b.z1, { W: mk(), E: off(16), N: mk(10, [3, 4]), S: mod() }, { ES: 1 });
  b = block('C', 'avenue', 'villaRd', 'north', 'central');
  fillBlock(r, b.x0, b.x1, b.z0, b.z1, { W: off(17), E: mod(14), N: mod(), S: mod(15) }, { WS: 1 });
  b = block('D', 'herring', 'market', 'central', 'south');
  fillBlock(r, b.x0, b.x1, b.z0, b.z1, { W: old(), E: mk(), N: mk(), S: mk(12, [3, 4]) });
  b = block('E', 'market', 'avenue', 'central', 'south');
  fillBlock(r, b.x0, b.x1, b.z0, b.z1, { W: mk(), E: mod(15), N: mod(), S: mk() }, { EN: 1 });
  b = block('F', 'avenue', 'villaRd', 'central', 'south');
  fillBlock(r, b.x0, b.x1, b.z0, b.z1, { W: null, E: mod(14), N: null, S: null });
  lot({ type: 'needle', x0: 19, x1: 41, z0: 5.5, z1: 27.5, front: 'W', floors: 100, name: 'needle' });
  b = block('G', 'herring', 'market', 'south', 'corniche');
  fillBlock(r, b.x0, b.x1, b.z0, b.z1, { W: old(), E: mk(), N: mk(12, [3, 4]), S: cor() });
  b = block('H', 'market', 'avenue', 'south', 'corniche');
  fillBlock(r, b.x0, b.x1, b.z0, b.z1, { W: mk(), E: cor(), N: mk(), S: cor() });
  block('Square', 'avenue', 'villaRd', 'south', 'corniche', { open: true });
  // Garage block: forecourt open to Villa Road, buildings behind
  b = block('J', 'villaRd', 'east', 'central', 'south');
  fillBlock(r, b.x0 + 26, b.x1, b.z0, b.z1, { E: mod(15), N: mod(16), S: mod(15), W: null });
  lot({ type: 'garage', x0: b.x0 + 12, x1: b.x0 + 26, z0: b.z0 + 14, z1: b.z1 - 16, front: 'W', floors: 1, name: 'garage' });
  lot({ type: 'market', x0: b.x0, x1: b.x0 + 26, z0: b.z0, z1: b.z0 + 14, front: 'N', floors: 3 });
  lot({ type: 'market', x0: b.x0, x1: b.x0 + 26, z0: b.z1 - 16, z1: b.z1, front: 'S', floors: 3 });
  b = block('K', 'villaRd', 'east', 'south', 'corniche', { parking: { x0: 130, x1: 170.75, z0: 69.25, z1: 111.75 } });
  fillBlock(r, b.x0, 130, b.z0, b.z1, { W: mod(15), E: mod(14), N: mod(15), S: cor(16) });
  lot({ type: 'corniche', x0: 130, x1: 152, z0: b.z1 - 16, z1: b.z1, front: 'S', floors: 12 });
  lot({ type: 'corniche', x0: 152, x1: b.x1, z0: b.z1 - 16, z1: b.z1, front: 'S', floors: 15 });
  // Two slim blocks beside the headland and harbour roads
  b = block('L', 'west', 'herring', 'south', 'corniche'); for (const [a, c] of split(r, b.z0, b.z1, 13, 17)) lot({ type: 'old', x0: b.x0, x1: b.x1, z0: a, z1: c, front: 'E', floors: r.int(2, 3) });
  b = block('M', 'east', 'harbour', 'south', 'corniche'); for (const [a, c] of split(r, b.z0, b.z1, 15, 21)) lot({ type: 'modern', x0: b.x0, x1: b.x1, z0: a, z1: c, front: 'W', floors: r.int(8, 14) });
  // Outer rows that close the town
  const wx = X('herring', -1), ex = X('east', 1), nz = Z('north', -1), so = Z('south', -1);
  for (const [a, c] of split(r, -205, so, 9.5, 12.5)) lot({ type: 'old', x0: wx - 9.5, x1: wx, z0: a, z1: c, front: 'E', floors: r.int(2, 3) });
  for (const [a, c] of split(r, wx, 83.5, 12, 17)) lot({ type: a < -84 ? 'old' : 'market', x0: a, x1: c, z0: nz - 14, z1: nz, front: 'S', floors: a < -84 ? 2 : r.int(5, 8) }); // kept low where the mosque shows at the end of Herringbone Street
  for (const [a, c] of split(r, -42, so, 15, 21)) lot({ type: 'modern', x0: ex, x1: ex + 9.5, z0: a, z1: c, front: 'W', floors: r.int(8, 14) });
  // Paved ground outside the blocks that has a rounded street corner of its own
  outer.push({ name: 'OW', kx0: wx - 11, kx1: V.herring.x - V.herring.w / 2, kz0: -215, kz1: H.south.z - H.south.w / 2, r: [0, 0, KERB_R, 0] }, { name: 'OE', kx0: V.east.x + V.east.w / 2, kx1: ex + 11, kz0: -41, kz1: H.south.z - H.south.w / 2, r: [0, 0, 0, KERB_R] });
}
// Named hero lots
const near = (type, x, z) => lots.filter((l) => l.type === type).sort((p, q) => Math.hypot((p.x0 + p.x1) / 2 - x, (p.z0 + p.z1) / 2 - z) - Math.hypot((q.x0 + q.x1) / 2 - x, (q.z0 + q.z1) / 2 - z))[0];
export const bakery = near('old', -116, -124); bakery.name = 'bakery'; bakery.floors = 3; bakery.enter = 'bakery';
near('market', -48, 20).enter = 'cafe'; near('market', -48, -76).enter = 'supplies'; near('modern', 52, 18).enter = 'market'; near('corniche', 141, 120).enter = 'hotel'; near('garage', 100, 15).enter = 'garage';
{ const a = near('old', -112, 12), b = lots.find((l) => l.type === 'old' && l.x0 === a.x0 && Math.abs(l.z0 - a.z1) < .01); a.z1 = b.z1; a.enter = 'souk'; a.floors = 2; lots.splice(lots.indexOf(b), 1); }
export { lots };

// ---- roads graph ----
const nodes = [], edges = [];
const N = {}; const key = (v, h) => v + ':' + h;
const vs = Object.entries(V), hs = Object.entries(H);
for (const [vn, v] of vs) for (const [hn, h] of hs) {
  if (h.z < v.z0 || h.z > v.z1 || v.x < h.x0 || v.x > h.x1) continue;
  if (vn === 'avenue' && hn === 'central') continue;
  const signal = (hn === 'central' && vn !== 'herring' && vn !== 'east') || (hn === 'corniche' && (vn === 'avenue' || vn === 'villaRd')) || (hn === 'south' && (vn === 'avenue' || vn === 'villaRd'));
  N[key(vn, hn)] = nodes.push({ x: v.x, z: h.z, ...(signal ? { signal: true } : {}) }) - 1;
}
const R = ROUNDABOUT.lane, ring = [];
for (let i = 0; i < 8; i++) { const a = -i * Math.PI / 4; ring.push(nodes.push({ x: ROUNDABOUT.x + Math.cos(a) * R, z: ROUNDABOUT.z + Math.sin(a) * R, ring: true }) - 1); } // E, NE, N, NW, W, SW, S, SE
for (let i = 0; i < 8; i++) edges.push([ring[i], ring[(i + 1) % 8], { lanes: 1, speed: 7, oneway: true }]);
const link = (a, b, lanes, speed) => edges.push([a, b, { lanes, speed }]);
for (const [vn, v] of vs) {
  const ns = hs.filter(([hn]) => N[key(vn, hn)] !== undefined || (vn === 'avenue' && hn === 'central')).map(([hn]) => hn);
  for (let i = 0; i + 1 < ns.length; i++) {
    let a = N[key(vn, ns[i])], b = N[key(vn, ns[i + 1])];
    if (a === undefined) a = ring[6]; if (b === undefined) b = ring[2];
    link(a, b, v.w >= BIG ? 2 : 1, vn === 'herring' || vn === 'market' ? 9 : vn === 'west' || vn === 'harbour' ? 11 : 13);
  }
}
for (const [hn, h] of hs) {
  const ns = vs.filter(([vn]) => N[key(vn, hn)] !== undefined || (vn === 'avenue' && hn === 'central')).map(([vn]) => vn).sort((p, q) => V[p].x - V[q].x);
  for (let i = 0; i + 1 < ns.length; i++) {
    let a = N[key(ns[i], hn)], b = N[key(ns[i + 1], hn)];
    if (a === undefined) a = ring[0]; if (b === undefined) b = ring[4];
    link(a, b, h.w >= BIG ? 2 : 1, 13);
  }
}
export const roads = { nodes, edges };

// ---- sidewalk graph: both pavements of every street, zebra crossings, alleys, the square, promenade and beach ----
const sn = [], se = [];
export const sidewalks = { nodes: sn, edges: se };
const node = (x, z) => { const k = sn.findIndex((n) => Math.abs(n.x - x) < .3 && Math.abs(n.z - z) < .3); return k >= 0 ? k : sn.push({ x, z }) - 1; };
const walk = (...p) => { for (let i = 0; i + 1 < p.length; i++) { const a = typeof p[i] === 'number' ? p[i] : node(...p[i]), b = typeof p[i + 1] === 'number' ? p[i + 1] : node(...p[i + 1]); if (a !== b && !se.some((e) => (e[0] === a && e[1] === b) || (e[0] === b && e[1] === a))) se.push([a, b]); } };
/** a node on the nearest existing edge, splitting it */
const tap = (x, z) => { let m = null, d = 1e9; se.forEach((e, i) => { const p = sn[e[0]], q = sn[e[1]], l = (q.x - p.x) ** 2 + (q.z - p.z) ** 2, t = Math.max(0, Math.min(1, ((x - p.x) * (q.x - p.x) + (z - p.z) * (q.z - p.z)) / l)), X = p.x + (q.x - p.x) * t, Z = p.z + (q.z - p.z) * t, k = Math.hypot(X - x, Z - z); if (k < d) { d = k; m = [i, X, Z]; } }); const k = node(m[1], m[2]), e = se[m[0]]; if (k !== e[0] && k !== e[1]) { se.splice(m[0], 1); se.push([e[0], k], [k, e[1]]); } return k; };
{
  const inset = (r) => r.w / 2 + r.sw - 1.1, C = {}, has = (v, h) => H[h].z >= V[v].z0 && H[h].z <= V[v].z1 && V[v].x >= H[h].x0 && V[v].x <= H[h].x1;
  const VS = Object.keys(V).sort((p, q) => V[p].x - V[q].x), HS = Object.keys(H).sort((p, q) => H[p].z - H[q].z), RW = 22.5;
  for (const v of VS) for (const h of HS) if (has(v, h)) for (const a of [-1, 1]) for (const b of [-1, 1]) {
    const villaE = v === 'villaRd' && a > 0 && (h === 'north' || (h === 'central' && b < 0)), villaS = h === 'central' && b < 0 && (v === 'east' || (v === 'villaRd' && a > 0)); // the villa wall leaves a narrower pavement
    const x = villaE ? VILLA.x0 - 1.75 : v === 'harbour' && a > 0 ? 223.4 : V[v].x + a * inset(V[v]), z = villaS ? VILLA.z1 + 1.75 : h === 'corniche' && b > 0 ? 154.4 : H[h].z + b * inset(H[h]);
    if (v === 'avenue' && h === 'central') { const n = node(x, H[h].z + b * RW), m = node(V[v].x + a * RW, z); C[v + h + a + b] = { v: n, h: m }; walk(n, m); }
    else if (villaE && villaS) { const n = node(x, VILLA.z1 - 5.5), m = node(VILLA.x0 + 5.5, z); C[v + h + a + b] = { v: n, h: m }; walk(n, [VILLA.x0 - .1, VILLA.z1 + .1], m); }
    else { const n = node(x, z); C[v + h + a + b] = { v: n, h: n }; }
  }
  for (const v of VS) { const L = HS.filter((h) => has(v, h)); L.forEach((h, i) => { walk(C[v + h + -1 + -1].v, C[v + h + 1 + -1].v); walk(C[v + h + -1 + 1].v, C[v + h + 1 + 1].v); if (L[i + 1]) for (const a of [-1, 1]) walk(C[v + h + a + 1].v, C[v + L[i + 1] + a + -1].v); }); }
  for (const h of HS) { const L = VS.filter((v) => has(v, h)); L.forEach((v, i) => { walk(C[v + h + -1 + -1].h, C[v + h + -1 + 1].h); walk(C[v + h + 1 + -1].h, C[v + h + 1 + 1].h); if (L[i + 1]) for (const b of [-1, 1]) walk(C[v + h + 1 + b].h, C[L[i + 1] + h + -1 + b].h); }); }
  // alleys
  for (const [x0, x1] of [[-119.1, -75.9], [-56.1, -13.2]]) walk(tap(x0, ALLEY.z), tap(x1, ALLEY.z));
  // the square: ring round the fountain with four ways in
  const cx = 37.5, cz = 98.5, ring = Array.from({ length: 12 }, (_, i) => node(cx + Math.sin(i * Math.PI / 6) * 6.6, cz + Math.cos(i * Math.PI / 6) * 6.6)); ring.forEach((k, i) => walk(k, ring[(i + 1) % 12]));
  walk(tap(40, 65), [40, 88], ring[5]); walk(tap(40, 132), [40, 120], [40, 112], ring[0]); walk(tap(10, 98.5), [22, 98.5], ring[9]); walk(tap(66, 101.3), [58, 101.3], [47, 101.3], ring[3]);
  // promenade walk
  const P = []; for (let x = -222; x <= 214; x += 436 / 16) P.push(node(x, 160)); walk(...P);
  for (const v of VS) for (const a of [-1, 1]) { const n = sn[C[v + 'corniche' + a + 1].h]; walk(C[v + 'corniche' + a + 1].h, tap(n.x, 160)); }
  const wx = V.west.x - inset(V.west); walk(tap(-222, 160), [-222, 147], [-205, 141], [-178, 139], tap(wx, 139));
  // down to the boardwalk, and out along the pier
  const bz = BOARDWALK.z, B = []; for (const x of [BOARDWALK.x0, -122, -90, -62, -26, 6, 28, PIER.x, 66, 94, 128, 160, BOARDWALK.x1]) B.push(node(x, bz)); walk(...B);
  for (const r of RAMPS) walk(tap(r.x + 3, 160), [r.x + 3, 171], tap(r.x + 3, bz)); for (const s of STAIRS) walk(tap(s.x + .85, 160), [s.x + .85, 171], node(s.x, bz));
  walk(node(PIER.x, bz), [PIER.x, PIER.z0 - 1], [PIER.x - 1, PIER.z1], [PIER.x - 1, PIER.head.z0 + 2], [PIER.x - 5, PIER.head.z0 + 4], [PIER.x - 5, PIER.z2 - 3], [PIER.x + 5, PIER.z2 - 3], [PIER.x + 5, PIER.head.z0 + 4], [PIER.x + 1.2, PIER.head.z0 + 2], [PIER.x + 1.2, PIER.z1], [PIER.x, PIER.z0 - 1]);
  walk(tap(MARINA.x, 160), [MARINA.x, 171], [MARINA.x, 214], [MARINA.x, 234], [MARINA.x, MARINA.z2 - 1]); for (const f of MARINA.fingers.slice(0, 2)) { walk(node(MARINA.x, f.z), [MARINA.x + f.e - 1, f.z]); walk(node(MARINA.x, f.z), [MARINA.x - f.w + 1, f.z]); }
  // Safir FM forecourt
  walk(tap(wx, 98), [-175.4, 98]);
}

// ---- spawns ----
const PI = Math.PI;
export const spawn = {
  car: { x: -133.2, z: -146, h: 0 },
  hero: { x: -135.2, z: -148.5, h: PI / 2 },
  lookouts: [{ x: -128.5, z: -66, h: PI }, { x: -131.5, z: 22, h: PI }],
  gang: [{ x: 126, z: -98, h: PI * 0.8 }, { x: 168, z: -92, h: -2.4 }, { x: 112, z: -150, h: 1.2 }, { x: 178, z: -166, h: -0.8 }, { x: 152, z: -124, h: 0.3 }, { x: 134, z: -124, h: -0.3 }],
  boss: { x: 146, z: -125.5, h: 0 },
  radio: { x: -165.6, z: 92, h: 0 },
  docks: { x: 217.8, z: 114, h: PI },
  cd: { x: 308.6, z: 59.4 },
  dockGang: [{ x: 243, z: 100.4, h: -PI / 2 }, { x: 262, z: 106, h: -PI / 2 }, { x: 281, z: 92.4, h: -PI / 2 }, { x: 246, z: 138, h: PI }, { x: 268, z: 134.4, h: -PI / 2 }, { x: 291, z: 104.5, h: -PI / 2 }, { x: 281, z: 72.5, h: -PI / 2 }, { x: 304, z: 70, h: -PI / 2 }, { x: 298, z: 61, h: -1.2 }, { x: 262, z: 154, h: -2.2 }, { x: 300, z: 134, h: -PI / 2 }, { x: 236, z: 62, h: -1 }],
  villaGang: [{ x: 128.6, z: -60, h: 1.2 }, { x: 152, z: -64, h: -1.2 }, { x: 121.4, z: -88, h: .8 }, { x: 160, z: -84, h: -.8 }, { x: 98, z: -116, h: -PI / 2 }, { x: 120.8, z: -127, h: .6 }, { x: 171, z: -118, h: -.8 }, { x: 149, z: -128.6, h: 0 }],
  weapons: [{ x: -172, z: 86, kind: 'pistol' }, { x: 90, z: 28.8, kind: 'pistol' }, { x: 230, z: 80.6, kind: 'smg' }, { x: 272, z: 101, kind: 'shotgun' }, { x: 286, z: 78, kind: 'rifle' }, { x: 118, z: -46, kind: 'smg' }, { x: 160, z: -152, kind: 'rifle' }, { x: 104, z: -190, kind: 'shotgun' }, { x: 37.5, z: 285.4, kind: 'rifle' }, { x: -35, z: -101, kind: 'shotgun' }],
  medkits: [{ x: 230, z: 66 }, { x: 253, z: 131 }, { x: 310, z: 80 }, { x: 276, z: 152 }, { x: 88, z: -60 }, { x: 156, z: -70 }, { x: 195, z: -140 }, { x: 112, z: -132 }, { x: -20, z: 200 }, { x: -96, z: 162 }],
  nitro: [{ x: -127.5, z: -112 }, { x: -132, z: -8 }, { x: -42, z: -101 }, { x: 26, z: 98.5 }, { x: 0, z: 100 }, { x: 150, z: 160 }],
  fuel: [{ x: 104, z: -74 }, { x: 192, z: -84 }, { x: 98, z: -178 }, { x: 160, z: -186 }, { x: 92.5, z: 14 }, { x: 40, z: -170 }],
  parked: [
    // at the kerbs, clear of every corner; headings follow the lane (drive on the right)
    ...[-136, -86, -74, 26, 84, 92, 110].map((z) => kerb('market', -1, z)), ...[-144, -120, -80, -66, 8, 34, 84, 106].map((z) => kerb('market', 1, z)),
    ...[-140, -128, -112, -78, 28, 84, 112].map((z) => kerb('avenue', -1, z)), ...[-146, -134, -92, -72, 20, 34, 90].map((z) => kerb('avenue', 1, z)),
    ...[-145, -90, -66, 82, 100].map((z) => kerb('villaRd', 1, z)), ...[2, 24, 80, 106].map((z) => kerb('east', -1, z)),
    ...[-100, -40, 44].map((x) => kerb('north', -1, x)), ...[-104, -34, 34, 50, 150].map((x) => kerb('south', 1, x)), ...[-108, -90, -34, 98, 118, 156].map((x) => kerb('corniche', -1, x)),
    // car park off East Street
    ...[72, 75, 81, 90, 96].map((z) => ({ x: 134.6, z: z + 0.5, h: PI / 2 })), ...[72, 75, 78, 96].map((z) => ({ x: 166.6, z: z + 0.5, h: -PI / 2 })),
    // garage forecourt and villa court
    { x: 87.6, z: 22, h: PI / 2 }, { x: 87.6, z: 26.4, h: PI / 2 }, { x: 158, z: -110, h: -0.9 }, { x: 122, z: -112, h: 1.9 },
  ],
};
function kerb(name, side, t) { const r = V[name] || H[name], o = side * (r.w / 2 - 1.15); return V[name] ? { x: r.x + o, z: t, h: side < 0 ? 0 : PI } : { x: t, z: r.z + o, h: side < 0 ? -PI / 2 : PI / 2 }; }

export const shots = {
  herringbone: { pos: [-130.5, 2.0, -156], look: [-129.6, 4.2, -90] },
  bakery: { pos: [-131.8, 1.75, -132], look: [-122, 3.0, -122.5] },
  alley: { pos: [-117, 1.7, -101.6], look: [-90, 3.2, -100.6] },
  market: { pos: [-66.6, 1.8, -20 + 26], look: [-64.5, 4.0, 60] },
  roundabout: { pos: [-21, 2.6, -13], look: [6, 9, -42] },
  avenue: { pos: [1.5, 2.2, 52], look: [-0.5, 10, -30] },
  square: { pos: [18, 2.2, 126], look: [44, 4.5, 88] },
  garage: { pos: [76, 2.0, 34], look: [96, 2.6, 12] },
  promenade: { pos: [-40, 2.4, 158], look: [30, 3.4, 156] },
  seafrontCity: { pos: [40, 9, 200], look: [-10, 9, 120] },
  villaGate: { pos: [140.5, 2.0, -31], look: [142, 4.5, -120] },
  villa: { pos: [126, 2.2, -108], look: [147, 5.0, -140] },
  villaPool: { pos: [190, 2.6, -108], look: [160, 4.4, -140] },
  skyline: { pos: [-125, 46, 165], look: [40, 6, -40] },
  beach: { pos: [-29, 0.7, 211], look: [40, 0.2, 199] },
  pier: { pos: [14, 0.8, 214], look: [38, 1.2, 262] },
  docks: { pos: [228.5, 2.4, 131], look: [276, 5.2, 108] },
  radio: { pos: [-154, 2.2, 127], look: [-186, 11, 88] },
  souk: { pos: [-134, 2.2, -118], look: [-128, 11, -200] },
  boulevard: { pos: [3, 2.4, -140], look: [0, 24, -30] },
  needle: { pos: [-30, 3, 62], look: [30, 120, 16] },
  marina: { pos: [176, 6, 178], look: [206, 0, 238] },
  monorail: { pos: [20, 3, 140], look: [64, 9, 160] },
  aerialVilla: { pos: [70, 38, -44], look: [146, 2, -140] },
};
