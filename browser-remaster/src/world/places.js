// The docks, Safir FM, pier, beach and villa cover: positions and solid footprints. Pure data.
// Collider `h` is the absolute height of the top, so it also works on the sand, which lies below street level.
import { DOCKS, RADIO, PIER, WALL, RAMPS, STAIRS, BUOYS, WATER, sandHeight, WALLGAPS, MARINA, RAIL } from './coast.js';
import { rng } from './rng.js';
// [x, z, along: 0 = X, 1 = Z, length m, stack, livery]
const L20 = 6.06, L40 = 12.19;
export const CONTAINERS = [
  [236, 95, 0, L40, 2, 0], [236, 97.6, 0, L40, 1, 3], [252, 95.4, 0, L40, 1, 1], [274, 95, 0, L40, 2, 2], [274, 97.6, 0, L40, 2, 0], [291, 96.4, 0, L40, 1, 3], [309, 95, 0, L20, 2, 1], [313.8, 102, 1, L40, 2, 2],
  [239, 109, 0, L40, 1, 2], [256, 109.6, 1, L20, 1, 0], [266, 110, 0, L20, 2, 1], [284, 110, 0, L40, 2, 3], [284, 112.6, 0, L40, 1, 1], [302, 111, 0, L40, 1, 0],
  [250, 120.6, 0, L40, 2, 3], [272, 122.4, 0, L40, 1, 2], [293, 122, 0, L40, 2, 1], [309, 121.6, 0, L20, 1, 2],
  [236, 142, 0, L40, 2, 1], [236, 144.6, 0, L40, 2, 0], [254, 143, 0, L40, 1, 2], [274, 142, 0, L40, 2, 3], [274, 144.6, 0, L40, 1, 1], [292, 143, 0, L40, 2, 0], [309, 143.6, 0, L20, 1, 3], [262.6, 131.6, 1, L20, 1, 0], [286, 131.4, 1, L20, 1, 2], [305, 131.6, 0, L20, 2, 3],
];
export const SHED = { x0: 266, x1: 312, z0: 55, z1: 84, h: 8.4, t: 0.35, doorsS: [[272, 279.5], [297, 304.5]], doorW: [69, 77] };
export const CRANE = { x: 268, z0: 154.5, z1: 168.5, w: 15 };
export const SHIP = { x0: 236, x1: 312, z0: 175, z1: 191 };
export const STATION = { x0: -204, x1: -180, z0: 80, z1: 102, h: 9.2, mast: { x: -212, z: 118, h: 46 }, hut: [-217.6, 112.6] };
export const LIFEGUARD = { x: -36, z: 209 };
export const BEACHED = [[-108, 208, 0.5], [-101, 209.5, 0.25], [118, 207.5, -0.4], [110, 210, 2.7], [-150, 205, 0.9]];       // x, z, heading
export const MOORED = [[27, 262, 0.05], [48, 252, 3.0], [27.5, 243, 0.02], [50, 284, 1.6], [-90, 262, 0.7], [-130, 280, 2.2], [120, 270, 1.1], [152, 258, 4.1], [-24, 288, 5.0], [80, 300, 0.4]];
export const LOWWALLS = [[128.6, -57.8, 0], [152, -61.8, 0], [121.4, -85.6, -0.5], [160, -81.6, 0.5], [95.6, -116.4, 1.57], [122.4, -124.8, 0.4], [169.4, -115.8, -0.5], [104, -70, 0.3], [184, -66, -0.3], [112, -172, 0.2], [172, -178, 1.3]]; // stone garden walls, 3.6 m, chest-low
export const BILLBOARDS = [ // x, z, heading of the face, ad, height of the lower edge
  [-174, 128.4, 1.05, 0, 3.4], [-45, 168.7, Math.PI, 1, 3.4], [223.9, 101, -Math.PI / 2, 2, 3.4], [205, 156.4, -2.6, 3, 3.4], [86.4, 33.4, -Math.PI / 2, 4, 3.6], [173.4, 96.6, Math.PI / 2, 5, 3.4]];
{ const r = rng(910); var ROCKS = []; // breakwater, west headland, quay corner: [x, z, size, rise]
  for (let i = 0; i < 64; i++) { const t = i / 63; ROCKS.push([306 - t * 118 + r.range(-.8, .8), 226 + t * 68 + r.range(-.8, .8), r.range(2.3, 3.6), r.range(.3, 1.4)]); }
  for (let i = 0; i < 34; i++) { const t = i / 33; ROCKS.push([-229 + Math.sin(t * 5) * 3 + t * 5, 174 + t * 62, r.range(2.4, 4.2) * (1 - t * .3), r.range(1.2, 3.6) * (1 - t * .5)]); }
  for (let i = 0; i < 16; i++) ROCKS.push([224 - i * .9 + r.range(-1, 1), 174 + i * 2.3, r.range(1.9, 3), r.range(.2, 1.2)]); }
export { ROCKS };
export const LIGHTHOUSE = { x: 185, z: 297 };

export function placeColliders(box, circle) {
  const D = DOCKS, W = WALL, P = PIER, w = .3;
  // sea wall, open at ramps and stairs
  let x = W.x0; for (const g of WALLGAPS().sort((a, b) => a.x - b.x)) { box(x, g.x - g.hw, W.z0, W.z1, .98); x = g.x + g.hw; } box(x, W.x1 + .5, W.z0, W.z1, .98);
  for (const x of RAIL.columns()) if (x > -232) circle(x, RAIL.z, .72, 8); box(RAIL.station.lift - 1.2, RAIL.station.lift + 1.2, RAIL.z - 1.2, RAIL.z + 1.2, 9);
  for (const [x, z, h, L] of MARINA.yachts) box(x - L * .13, x + L * .13, z - L / 2, z + L / 2, WATER + L * .2);
  for (const s of STAIRS) { for (const q of [-1, 1]) box(s.x + q * (s.hw + .2) - .2, s.x + q * (s.hw + .2) + .2, W.z1, 175, .3); circle(s.x, 169.6, .14, 1); }
  box(W.x0 - 1, W.x0 + .6, 50, W.z1, 1.1); // west parapet of the headland
  // pier: rails, closed below deck level where the deck is clear of the sand
  for (const q of [-1, 1]) box(P.x + q * P.hw - .1, P.x + q * P.hw + .1, P.z0 + 3, P.head.z0, 1.1, { shot: false });
  for (const q of [-1, 1]) { box(P.x + q * P.head.hw - .1, P.x + q * P.head.hw + .1, P.head.z0, P.z2, 1.1, { shot: false }); const a = P.x + q * P.hw, b = P.x + q * P.head.hw; box(Math.min(a, b), Math.max(a, b), P.head.z0 - .1, P.head.z0 + .1, 1.1, { shot: false }); box(Math.min(P.x + q * 1.6, b), Math.max(P.x + q * 1.6, b), P.z2 - .1, P.z2 + .1, 1.1, { shot: false }); }
  for (const q of [-1.25, 1.25]) circle(P.x + q, P.z0 + 1, .13, -.6);
  // docks: yard wall with two gates, quay edge, warehouse, containers, crane, ship
  let z = D.z0; for (const g of D.gates) { box(D.x0 - w, D.x0 + w, z, g - D.ghw, 3); z = g + D.ghw; } box(D.x0 - w, D.x0 + w, z, D.z1, 3); box(D.x0 - w, D.x1 + w, D.z0 - w, D.z0 + w, 3); box(D.x1 - w, D.x1 + w, D.z0, D.z1, 3); box(D.x0, D.x1 + 4, D.z1 - .5, D.z1 + .1, .42);
  box(205, D.x0, D.z0 - 3.6, D.z0 - 3.1, 3); box(D.x0 - w, D.x0 + w, D.z0 - 3.4, D.z0, 3);
  const S = SHED, t = S.t; box(S.x0, S.x1, S.z0, S.z0 + t, S.h); box(S.x1 - t, S.x1, S.z0, S.z1, S.h); box(S.x0, S.x0 + t, S.z0, S.doorW[0], S.h); box(S.x0, S.x0 + t, S.doorW[1], S.z1, S.h); let a = S.x0; for (const [p, q] of S.doorsS) { box(a, p, S.z1 - t, S.z1, S.h); a = q; } box(a, S.x1, S.z1 - t, S.z1, S.h);
  for (const [x0, x1, z0, z1] of RACKS) box(x0, x1, z0, z1, 3.3); for (const cx of [281.3, 296.6]) for (const cz of [64.4, 74.4]) circle(cx, cz, .2, S.h);
  for (const [cx, cz, al, len, st] of CONTAINERS) { const hx = al ? 1.22 : len / 2, hz = al ? len / 2 : 1.22; box(cx - hx, cx + hx, cz - hz, cz + hz, 2.6 * st); }
  const C = CRANE; for (const q of [-1, 1]) for (const cz of [C.z0, C.z1]) box(C.x + q * C.w / 2 - .7, C.x + q * C.w / 2 + .7, cz - .7, cz + .7, 26);
  box(SHIP.x0, SHIP.x1, SHIP.z0, SHIP.z1, 5); box(226.2, 230.2, 52, 55.2, 3);
  // Safir FM
  const R = RADIO, Q = STATION; box(R.x0, -151, R.z0 - .6, R.z0, 3); box(Q.x1, Q.x1 + 3.6, 88.6, 88.9, 3); box(Q.x1, Q.x1 + 3.6, 95.1, 95.4, 3); for (const p of [-1, 1]) for (const q of [-1, 1]) circle(Q.mast.x + p * 1.7, Q.mast.z + q * 1.7, .3, Q.mast.h); box(Q.hut[0] - 1.6, Q.hut[0] + 1.6, Q.hut[1] - 1.3, Q.hut[1] + 1.3, 2.8);
  for (const [x0, x1, z0, z1] of STATIONBEDS) box(x0, x1, z0, z1, .75);
  // beach and water
  { const g = sandHeight(LIFEGUARD.x, LIFEGUARD.z); box(LIFEGUARD.x - 1.7, LIFEGUARD.x + 1.7, LIFEGUARD.z - 1.7, LIFEGUARD.z + 1.7, g + 4.6); }
  for (const [bx, bz, h] of BEACHED) box(bx - .9, bx + .9, bz - 3, bz + 3, sandHeight(bx, bz) + 1, { rot: h }); for (const [bx, bz, h] of MOORED) box(bx - 1.3, bx + 1.3, bz - 4.6, bz + 4.6, WATER + 1.4, { rot: h });
  for (const [rx, rz, s, k] of ROCKS) circle(rx, rz, s * .86, WATER + k + .6); circle(LIGHTHOUSE.x, LIGHTHOUSE.z, 4.3, 14);
  for (const [lx, lz, h] of LOWWALLS) box(lx - 1.8, lx + 1.8, lz - .25, lz + .25, 1.05, { rot: h });
  for (const [bx, bz, h] of BILLBOARDS) for (const q of [-2.1, 2.1]) circle(bx + Math.cos(h) * q, bz - Math.sin(h) * q, .16, 9, { shot: false });
}
export const RACKS = [[283, 294.5, 60.2, 61.5], [283.5, 295, 67.2, 68.5], [301, 311.4, 63.6, 64.9], [270, 277, 60, 61.3]];
export const STATIONBEDS = [[-179.4, -173.6, 104, 105.4], [-179.4, -173.6, 80.6, 82]];
export { BUOYS };
